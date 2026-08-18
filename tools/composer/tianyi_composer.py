#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
天依编曲器 v3 — Pocket Tianyi PC工具
格式适配: n=pinyin,note,dur  (与 synthesize_final.py 一致)
声库: 405音节 TD-PSOLA C4录制, 无需再手动选音频文件
"""

import os, sys, json, threading
import urllib.request, urllib.error
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTableWidget, QTableWidgetItem, QHeaderView, QToolBar,
    QPushButton, QLabel, QLineEdit, QSpinBox, QComboBox,
    QStatusBar, QMenuBar, QMenu, QFileDialog, QMessageBox,
    QInputDialog, QStyleFactory, QStyledItemDelegate,
    QAbstractItemView
)
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QAction

# ═══════════════════════════════════════════════════════════════
NOTE_NAMES = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]
OCTAVES = [4, 5, 3]
ALL_NOTES = [f"{n}{o}" for o in OCTAVES for n in NOTE_NAMES]

def name_to_midi(s):
    if not s or len(s)<2: return 60
    try: return (int(s[-1])+1)*12+NOTE_NAMES.index(s[:-1])
    except: return 60
def midi_to_name(m): return f"{NOTE_NAMES[m%12]}{m//12-1}"

def midi_to_jianpu(midi):
    """MIDI→简谱: C4=1, D4=2, ... B4=7, C5=8,..."""
    return midi - 60 + 1

def jianpu_to_midi(jp):
    """简谱→MIDI: 1=C4=60, 2=62,... 8=C5=72"""
    return 60 + jp - 1

JIANPU_LABELS = ["1=C4","2=D4","3=E4","4=F4","5=G4","6=A4","7=B4",
                 "8=C5","9=D5","10=E5","11=F5","12=G5","13=A5","14=B5"]

# ═══════════════════════════════════════════════════════════════
TY_BLUE="#66CCFF"; TY_DARK="#59B5E6"; TY_TEXT="#2C3E50"
QSS = f"""
QMainWindow {{ background-color: #F0F7FD; color: {TY_TEXT}; }}
QLabel {{ color: {TY_TEXT}; font-family: "Microsoft YaHei"; }}
QMenuBar {{ background-color: {TY_BLUE}; color: white; font-family: "Microsoft YaHei"; font-size: 13px; }}
QMenu {{ background-color: white; color: {TY_TEXT}; font-family: "Microsoft YaHei"; }}
QMenu::item {{ color: {TY_TEXT}; }} QMenu::item:selected {{ background-color: #E0F0FF; }}
QToolBar {{ background-color: {TY_BLUE}; border: none; padding: 4px; spacing: 6px; }}
QToolBar QLabel {{ color: white; font-size: 13px; }}
QPushButton {{ font-family: "Microsoft YaHei"; font-size: 12px; padding: 6px 16px; border-radius: 4px; border: none; color: white; }}
QTableWidget {{ background-color: white; alternate-background-color: #EDF7FD; border: 1px solid #C8DCF0; gridline-color: #D6E8FA; font-family: "Microsoft YaHei"; font-size: 13px; color: {TY_TEXT}; }}
QTableWidget::item {{ padding: 4px 8px; color: {TY_TEXT}; }}
QHeaderView::section {{ background-color: {TY_DARK}; color: white; font-family: "Microsoft YaHei"; font-size: 13px; font-weight: bold; padding: 8px 12px; border: none; }}
QLineEdit,QSpinBox {{ font-family: "Microsoft YaHei"; font-size: 13px; padding: 5px 8px; border: 1px solid #B0C4DE; border-radius: 3px; background-color: white; color: {TY_TEXT}; }}
QComboBox {{ font-family: "Microsoft YaHei"; font-size: 13px; padding: 4px 8px; border: 1px solid #B0C4DE; border-radius: 3px; background-color: white; color: {TY_TEXT}; }}
QComboBox QAbstractItemView {{ color: {TY_TEXT}; selection-background-color: #C0E4FF; }}
QStatusBar {{ background-color: {TY_DARK}; color: white; font-family: "Microsoft YaHei"; font-size: 12px; }}
QStatusBar QLabel {{ color: white; }}
"""

# ═══════════════════════════════════════════════════════════════
class UploadThread(QThread):
    finished_sig = Signal(str)
    def __init__(self,ip,filename,data):
        super().__init__(); self.ip=ip; self.filename=filename; self.data=data
    def run(self):
        try:
            boundary="----Tianyi"; body=bytearray()
            body.extend(f"--{boundary}\r\n".encode())
            body.extend(f'Content-Disposition: form-data; name="files"; filename="{self.filename}"\r\n'.encode())
            body.extend(b"Content-Type: application/octet-stream\r\n\r\n")
            body.extend(self.data.encode())
            body.extend(f"\r\n--{boundary}--\r\n".encode())
            req=urllib.request.Request(f"http://{self.ip}/upload",data=bytes(body),
                headers={"Content-Type":f"multipart/form-data; boundary={boundary}"})
            urllib.request.urlopen(req,timeout=10)
            self.finished_sig.emit("上传成功！已保存到 TF 卡 ヽ(・∀・)ﾉ")
        except urllib.error.URLError:
            self.finished_sig.emit("上传失败 — 硬件是否已开启 WIFI 模式？ (´;ω;`)")
        except Exception as e:
            self.finished_sig.emit(f"上传出错：{str(e)[:50]}")

# ═══════════════════════════════════════════════════════════════
class JianpuDelegate(QStyledItemDelegate):
    def __init__(self,parent=None):
        super().__init__(parent)
    def createEditor(self,parent,option,index):
        c=QComboBox(parent); c.addItems(JIANPU_LABELS); c.setStyleSheet("font-size:13px;"); return c
    def setEditorData(self,e,idx):
        v=idx.data(Qt.DisplayRole); e.setCurrentText(v) if v else None
    def setModelData(self,e,m,idx): m.setData(idx,e.currentText(),Qt.EditRole)

class TianyiComposer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("天依编曲器 — Pocket Tianyi Composer ☆*:.｡.")
        self.resize(850,580); self.setMinimumSize(700,450)
        self._build_menubar()
        self._build_toolbar()
        self._build_central()
        self._build_statusbar()
        self._demo_song()

    def _build_menubar(self):
        mb=self.menuBar()
        f=mb.addMenu("文件(&F)")
        f.addAction("新建",self._new_song,"Ctrl+N")
        f.addAction("打开 .song",self._open_song,"Ctrl+O")
        f.addAction("保存 .song",self._save_song,"Ctrl+S")
        f.addAction("导出到文件夹...",self._export_song,"Ctrl+E")
        f.addSeparator(); f.addAction("退出",self.close,"Ctrl+Q")
        e=mb.addMenu("编辑(&E)")
        e.addAction("添加音符",self._add_row,"Ctrl+A")
        e.addAction("删除最后一行",self._remove_last,"Ctrl+D")
        e.addAction("清空",self._clear_all)
        h=mb.addMenu("硬件(&H)")
        h.addAction("上传到硬件",self._upload,"Ctrl+U")
        h.addAction("设置硬件 IP...",self._set_ip)
        h.addAction("测试连接",self._test_conn)
        p=mb.addMenu("帮助")
        p.addAction("关于",self._about)
        p.addAction(".song 格式",self._help_format)

    def _build_toolbar(self):
        tb=self.addToolBar("主"); tb.setMovable(False)
        tb.addWidget(QLabel("  歌名："))
        self.title_edit=QLineEdit("未命名"); self.title_edit.setFixedWidth(130); tb.addWidget(self.title_edit)
        tb.addWidget(QLabel("  BPM："))
        self.bpm_spin=QSpinBox(); self.bpm_spin.setRange(30,300); self.bpm_spin.setValue(120)
        self.bpm_spin.setFixedWidth(60); tb.addWidget(self.bpm_spin)
        tb.addWidget(QLabel("  作者："))
        self.author_edit=QLineEdit(""); self.author_edit.setFixedWidth(100); tb.addWidget(self.author_edit)
        tb.addSeparator()
        s=lambda bg,c,b=False: f"QPushButton {{ background-color:{bg}; color:{c}; {'font-weight:bold;' if b else ''} }}"
        ba=QPushButton("＋ 添加音符"); ba.setStyleSheet(s("#66CCFF","white")); ba.clicked.connect(self._add_row); tb.addWidget(ba)
        bd=QPushButton("★ 加载示例"); bd.setStyleSheet(s("#F0C060","#2C3E50")); bd.clicked.connect(self._demo_song); tb.addWidget(bd)
        tb.addSeparator()
        bs=QPushButton("保存"); bs.setStyleSheet(s("#66CCFF","white")); bs.clicked.connect(self._save_song); tb.addWidget(bs)
        bu=QPushButton("上传到硬件"); bu.setStyleSheet(s("#7BC67E","white",True)); bu.clicked.connect(self._upload); tb.addWidget(bu)

    def _build_central(self):
        c=QWidget(); self.setCentralWidget(c)
        ly=QVBoxLayout(c); ly.setContentsMargins(8,4,8,8); ly.setSpacing(4)
        hint=QLabel("双击填拼音 | 音高选简谱号 | 时值填比例(1.0=全拍) | .song 输出格式: n=pinyin,note,dur")
        hint.setStyleSheet("color:#6A8099;font-size:12px;")
        ly.addWidget(hint)

        self.table=QTableWidget(0,4)
        self.table.setHorizontalHeaderLabels(["#","歌词 (拼音)","简谱音高","时值 (比例)"])
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().setVisible(False)
        hdr=self.table.horizontalHeader()
        hdr.setSectionResizeMode(0,QHeaderView.Fixed)
        hdr.setSectionResizeMode(1,QHeaderView.Interactive)
        hdr.setSectionResizeMode(2,QHeaderView.Fixed)
        hdr.setSectionResizeMode(3,QHeaderView.Stretch)
        self.table.setColumnWidth(0,36); self.table.setColumnWidth(1,100); self.table.setColumnWidth(2,90)
        self.table.setItemDelegateForColumn(2,JianpuDelegate(self.table))
        ly.addWidget(self.table,1)

        bb=QHBoxLayout(); bb.setSpacing(8)
        s2=lambda bg,c: f"QPushButton {{ background-color:{bg}; color:{c}; }}"
        bc=QPushButton("清空全部"); bc.setStyleSheet(s2("#FF6B8A","white")); bc.clicked.connect(self._clear_all); bb.addWidget(bc)
        bd=QPushButton("删除选中行"); bd.setStyleSheet(s2("#F08080","white")); bd.clicked.connect(self._remove_selected); bb.addWidget(bd)
        bb.addStretch()
        self.rc_label=QLabel("共 0 个音符"); bb.addWidget(self.rc_label)
        ly.addLayout(bb)

    def _build_statusbar(self):
        self.stbar=QStatusBar(); self.setStatusBar(self.stbar)
        self.st_label=QLabel("(′・ω・`)  欢迎使用天依编曲器～")
        self.stbar.addWidget(self.st_label,1)
        v=QLabel("Pocket Tianyi v3  ♪(๑ᴖ◡ᴖ๑)♪"); v.setStyleSheet("color:#F0C060;")
        self.stbar.addPermanentWidget(v)

    # ═══════════════════════════════════════════════════════════
    def _add_row(self,lyric="",jp_note=1,dur=0.75):
        r=self.table.rowCount(); self.table.insertRow(r)
        nr=QTableWidgetItem(str(r+1)); nr.setFlags(Qt.ItemIsEnabled)
        nr.setTextAlignment(Qt.AlignCenter); self.table.setItem(r,0,nr)
        self.table.setItem(r,1,QTableWidgetItem(lyric))
        nt=QTableWidgetItem(JIANPU_LABELS[jp_note-1]); nt.setTextAlignment(Qt.AlignCenter)
        self.table.setItem(r,2,nt)
        dr=QTableWidgetItem(str(dur)); dr.setTextAlignment(Qt.AlignCenter)
        self.table.setItem(r,3,dr)
        self._refresh_nums()
        self.st_label.setText(f"添加了第 {r+1} 个音符 (*^▽^*)")

    def _refresh_nums(self):
        for i in range(self.table.rowCount()):
            it=self.table.item(i,0); it.setText(str(i+1)) if it else None
        self.rc_label.setText(f"共 {self.table.rowCount()} 个音符")

    def _remove_selected(self):
        rows=sorted({i.row() for i in self.table.selectedIndexes()},reverse=True)
        for r in rows: self.table.removeRow(r)
        self._refresh_nums()
        if rows: self.st_label.setText(f"删除了 {len(rows)} 行 (｡･ω･｡)")

    def _remove_last(self):
        if self.table.rowCount(): self.table.removeRow(self.table.rowCount()-1); self._refresh_nums()

    def _clear_all(self):
        self.table.setRowCount(0); self._refresh_nums()
        self.st_label.setText("已清空 (´｡• ᵕ •｡`)")

    # ═══════════════════════════════════════════════════════════
    def _cell(self,row,col):
        it=self.table.item(row,col); return it.text().strip() if it else ""
    def _jianpu(self,row):
        txt=self._cell(row,2)
        try: return int(txt[:txt.index('=')]) if '=' in txt else int(txt)
        except: return 1

    def _make_song_text(self):
        ls=[f"# {self.title_edit.text()}"]
        if self.author_edit.text(): ls.append(f"# 作者: {self.author_edit.text()}")
        ls.append(f"t={self.bpm_spin.value()}"); ls.append("")
        notes=[]
        for r in range(self.table.rowCount()):
            py=self._cell(r,1); jp=self._jianpu(r); dur=self._cell(r,3) or "0.5"
            notes.append(f"{py},{jp},{dur}")
        for j in range(0,len(notes),8): ls.append("n="+"  ".join(notes[j:j+8]))
        ls.append(""); return "\n".join(ls)

    def _save_song(self):
        p,_=QFileDialog.getSaveFileName(self,"保存歌谱",f"{self.title_edit.text()}.song","Song (*.song)")
        if p:
            with open(p,'w',encoding='utf-8') as f: f.write(self._make_song_text())
            self.st_label.setText(f"已保存：{os.path.basename(p)} ☆*:.｡.")

    def _export_song(self):
        folder=QFileDialog.getExistingDirectory(self,"导出到文件夹...")
        if folder:
            fn=f"{self.title_edit.text()}.song"
            with open(os.path.join(folder,fn),'w',encoding='utf-8') as f: f.write(self._make_song_text())
            self.st_label.setText(f"已导出：{fn}")

    def _open_song(self):
        p,_=QFileDialog.getOpenFileName(self,"打开歌谱","","Song (*.song)")
        if not p: return
        with open(p,'r',encoding='utf-8') as f: content=f.read()
        self._parse_song(content)
        self.title_edit.setText(os.path.splitext(os.path.basename(p))[0])
        self.st_label.setText(f"已打开：{os.path.basename(p)} (′・ω・`)")

    def _parse_song(self,content):
        self._clear_all()
        for line in content.split('\n'):
            line=line.strip()
            if line.startswith('#') and '作者' in line: self.author_edit.setText(line.split('作者:')[-1].strip())
            elif line.startswith('t='):
                try:
                    self.bpm_spin.setValue(int(line[2:]))
                except: pass
            elif line.startswith('n='):
                for tok in line[2:].split():
                    parts=tok.split(',')
                    if len(parts)>=2:
                        py=parts[0]
                        try: jp=int(parts[1])
                        except: jp=1
                        dur=parts[2] if len(parts)>2 else "0.5"
                        self._add_row(py,jp,float(dur))

    def _new_song(self):
        if self.table.rowCount()>0:
            if QMessageBox.question(self,"新建","清空当前歌谱？")!=QMessageBox.Yes: return
        self._clear_all(); self.title_edit.setText("未命名"); self.bpm_spin.setValue(120); self.author_edit.setText("")

    def _demo_song(self):
        if self.table.rowCount()>0:
            if QMessageBox.question(self,"示例","替换为「生日歌」？")!=QMessageBox.Yes: return
        self._clear_all()
        self.title_edit.setText("生日歌"); self.author_edit.setText("Demo"); self.bpm_spin.setValue(120)
        for py,jp,dur in [
            ("zhu",5,0.75),("ni",5,0.75),("sheng",6,1.0),("ri",5,1.0),("kuai",1,1.0),("le",7,1.5),
            ("zhu",5,0.75),("ni",5,0.75),("sheng",6,1.0),("ri",5,1.0),("kuai",2,1.0),("le",1,1.5),
            ("zhu",5,0.75),("ni",5,0.75),("sheng",5,1.0),("ri",3,1.0),("kuai",1,1.0),("le",7,1.0),("le",6,1.5),
            ("zhu",4,0.75),("ni",4,0.75),("sheng",3,1.0),("ri",1,1.0),("kuai",2,1.0),("le",1,2.0),
        ]: self._add_row(py,jp,dur)

    # ═══════════════════════════════════════════════════════════
    def _upload(self):
        if self.table.rowCount()==0: QMessageBox.information(self,"提示","请先添加音符"); return
        self.st_label.setText("上传中..."); d=self._make_song_text()
        self.thread=UploadThread(self._ip(),f"{self.title_edit.text()}.song",d)
        self.thread.finished_sig.connect(lambda m: self.st_label.setText(m)); self.thread.start()

    def _test_conn(self):
        threading.Thread(target=lambda: urllib.request.urlopen(f"http://{self._ip()}/",timeout=5),daemon=True).start()
        self.st_label.setText("测试连接中...")

    def _set_ip(self):
        ip,ok=QInputDialog.getText(self,"设置 IP","硬件 IP：",text=self._ip())
        if ok and ip:
            try: Path.home().joinpath(".pocket_tianyi_ip").write_text(ip)
            except: pass

    def _ip(self):
        try: return Path.home().joinpath(".pocket_tianyi_ip").read_text().strip()
        except: return "192.168.4.1"

    def _about(self):
        QMessageBox.about(self,"关于","天依编曲器 v3\n\n"
            "歌谱格式: n=pinyin,note,dur\n"
            "简谱号: 1=C4 2=D4 ... 7=B4 8=C5\n\n"
            "声库: 405音节 TD-PSOLA C4录制\n"
            "引擎: td_psola.c (ESP32-S3)\n\n☆*:.｡.o(≧▽≦)o.｡.:*☆")

    def _help_format(self):
        QMessageBox.information(self,".song 格式",
            "# 注释\n# 作者: xx\nt=120\n\n"
            "n=pinyin,note,dur  pinyin,note,dur ...\n\n"
            "pinyin: 小写拼音  note: 简谱号1-14  dur: 时值比例\n"
            "例: n=zhu,5,0.75  ni,5,0.75  sheng,6,1.0")

def main():
    app=QApplication(sys.argv); app.setStyle(QStyleFactory.create("Fusion")); app.setStyleSheet(QSS)
    w=TianyiComposer(); w.show(); sys.exit(app.exec())
if __name__=='__main__': main()
