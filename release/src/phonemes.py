"""中文音素定义与录音指南。

采用 CV（辅音-元音）结构，覆盖现代汉语普通话全部合法音节。
录音时每个音节用第一声（阴平，55调）朗读。
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional


@dataclass
class Phoneme:
    symbol: str          # 音素符号 (拼音)
    category: str        # "initial" | "final" | "syllable"
    description: str     # 中文描述
    example: str         # 例字
    group: str           # 分组


# === 声母 (Initials) — 21个 ===
INITIALS: List[Phoneme] = [
    Phoneme("b",  "initial", "双唇不送气清塞音", "玻 (bō)",     "唇音"),
    Phoneme("p",  "initial", "双唇送气清塞音",   "坡 (pō)",     "唇音"),
    Phoneme("m",  "initial", "双唇鼻音",          "摸 (mō)",     "唇音"),
    Phoneme("f",  "initial", "唇齿清擦音",        "佛 (fó)",     "唇音"),
    Phoneme("d",  "initial", "舌尖不送气清塞音",  "得 (dé)",     "舌尖音"),
    Phoneme("t",  "initial", "舌尖送气清塞音",    "特 (tè)",     "舌尖音"),
    Phoneme("n",  "initial", "舌尖鼻音",          "讷 (nè)",     "舌尖音"),
    Phoneme("l",  "initial", "舌尖边音",          "勒 (lè)",     "舌尖音"),
    Phoneme("g",  "initial", "舌根不送气清塞音",  "哥 (gē)",     "舌根音"),
    Phoneme("k",  "initial", "舌根送气清塞音",    "科 (kē)",     "舌根音"),
    Phoneme("h",  "initial", "舌根清擦音",        "喝 (hē)",     "舌根音"),
    Phoneme("j",  "initial", "舌面不送气清塞擦音","基 (jī)",     "舌面音"),
    Phoneme("q",  "initial", "舌面送气清塞擦音",  "欺 (qī)",     "舌面音"),
    Phoneme("x",  "initial", "舌面清擦音",        "希 (xī)",     "舌面音"),
    Phoneme("zh", "initial", "舌尖后不送气清塞擦音","知 (zhī)",  "翘舌音"),
    Phoneme("ch", "initial", "舌尖后送气清塞擦音","蚩 (chī)",    "翘舌音"),
    Phoneme("sh", "initial", "舌尖后清擦音",      "诗 (shī)",    "翘舌音"),
    Phoneme("r",  "initial", "舌尖后浊擦音",      "日 (rì)",     "翘舌音"),
    Phoneme("z",  "initial", "舌尖前不送气清塞擦音","资 (zī)",   "平舌音"),
    Phoneme("c",  "initial", "舌尖前送气清塞擦音","雌 (cí)",     "平舌音"),
    Phoneme("s",  "initial", "舌尖前清擦音",      "思 (sī)",     "平舌音"),
]

# === 韵母 (Finals) — 39个 ===
FINALS: List[Phoneme] = [
    # 单韵母
    Phoneme("a",   "final", "开口呼 央低不圆唇",    "啊 (ā)",     "单韵母"),
    Phoneme("o",   "final", "开口呼 后半高圆唇",    "哦 (ō)",     "单韵母"),
    Phoneme("e",   "final", "开口呼 后半高不圆唇",  "鹅 (é)",     "单韵母"),
    Phoneme("e^",  "final", "开口呼 前半低不圆唇",  "诶 (ê)",     "单韵母"),
    Phoneme("i",   "final", "齐齿呼 前高不圆唇",    "衣 (yī)",    "单韵母"),
    Phoneme("u",   "final", "合口呼 后高圆唇",      "乌 (wū)",    "单韵母"),
    Phoneme("v",   "final", "撮口呼 前高圆唇",      "迂 (yū)",    "单韵母"),
    Phoneme("-i1", "final", "开口呼 舌尖前高不圆唇(zi/ci/si)", "资的韵母", "单韵母"),
    Phoneme("-i2", "final", "开口呼 舌尖后高不圆唇(zhi/chi/shi/ri)", "知的韵母", "单韵母"),
    Phoneme("er",  "final", "开口呼 卷舌央中不圆唇", "儿 (ér)",    "单韵母"),

    # 复韵母 - 前响
    Phoneme("ai",  "final", "开口呼 前响", "哀 (āi)",   "复韵母"),
    Phoneme("ei",  "final", "开口呼 前响", "欸 (ēi)",   "复韵母"),
    Phoneme("ao",  "final", "开口呼 前响", "凹 (āo)",   "复韵母"),
    Phoneme("ou",  "final", "开口呼 前响", "欧 (ōu)",   "复韵母"),

    # 复韵母 - 后响
    Phoneme("ia",  "final", "齐齿呼 后响", "鸦 (yā)",   "复韵母"),
    Phoneme("ie",  "final", "齐齿呼 后响", "椰 (yē)",   "复韵母"),
    Phoneme("ua",  "final", "合口呼 后响", "蛙 (wā)",   "复韵母"),
    Phoneme("uo",  "final", "合口呼 后响", "窝 (wō)",   "复韵母"),
    Phoneme("ve",  "final", "撮口呼 后响", "约 (yuē)",  "复韵母"),

    # 复韵母 - 中响
    Phoneme("iao", "final", "齐齿呼 中响", "腰 (yāo)",  "复韵母"),
    Phoneme("iou", "final", "齐齿呼 中响", "忧 (yōu)",  "复韵母"),
    Phoneme("uai", "final", "合口呼 中响", "歪 (wāi)",  "复韵母"),
    Phoneme("uei", "final", "合口呼 中响", "威 (wēi)",  "复韵母"),

    # 鼻韵母 - 前鼻音
    Phoneme("an",  "final", "开口呼 前鼻", "安 (ān)",   "鼻韵母"),
    Phoneme("en",  "final", "开口呼 前鼻", "恩 (ēn)",   "鼻韵母"),
    Phoneme("ian", "final", "齐齿呼 前鼻", "烟 (yān)",  "鼻韵母"),
    Phoneme("in",  "final", "齐齿呼 前鼻", "因 (yīn)",  "鼻韵母"),
    Phoneme("uan", "final", "合口呼 前鼻", "弯 (wān)",  "鼻韵母"),
    Phoneme("uen", "final", "合口呼 前鼻", "温 (wēn)",  "鼻韵母"),
    Phoneme("van", "final", "撮口呼 前鼻", "冤 (yuān)", "鼻韵母"),
    Phoneme("vn",  "final", "撮口呼 前鼻", "晕 (yūn)",  "鼻韵母"),

    # 鼻韵母 - 后鼻音
    Phoneme("ang",  "final", "开口呼 后鼻", "昂 (áng)",   "鼻韵母"),
    Phoneme("eng",  "final", "开口呼 后鼻", "鞥 (ēng)",   "鼻韵母"),
    Phoneme("ong",  "final", "合口呼 后鼻", "轰的韵母",   "鼻韵母"),
    Phoneme("iang", "final", "齐齿呼 后鼻", "央 (yāng)",  "鼻韵母"),
    Phoneme("ing",  "final", "齐齿呼 后鼻", "英 (yīng)",  "鼻韵母"),
    Phoneme("iong", "final", "撮口呼 后鼻", "雍 (yōng)",  "鼻韵母"),
    Phoneme("uang", "final", "合口呼 后鼻", "汪 (wāng)",  "鼻韵母"),
    Phoneme("ueng", "final", "合口呼 后鼻", "翁 (wēng)",  "鼻韵母"),
]

# === 零声母音节（仅韵母独立成音节）===
ZERO_INITIAL_SYLLABLES: List[str] = [
    "a", "o", "e", "e^", "ai", "ei", "ao", "ou",
    "an", "en", "ang", "eng", "er",
    "yi", "ya", "ye", "yao", "you", "yan", "yin", "yang", "ying", "yong",
    "wu", "wa", "wo", "wai", "wei", "wan", "wen", "wang", "weng",
    "yu", "yue", "yuan", "yun",
]

# === 完整音节表（CV组合） ===
# 格式: (声母, 韵母, 拼音写法, 例字)
SYLLABLE_MAP: List[tuple] = [
    # b 组
    ("b", "a",   "ba",  "八"),   ("b", "o",   "bo",  "波"),   ("b", "i",   "bi",  "逼"),
    ("b", "u",   "bu",  "不"),   ("b", "ai",  "bai", "掰"),   ("b", "ei",  "bei", "杯"),
    ("b", "ao",  "bao", "包"),   ("b", "an",  "ban", "班"),   ("b", "en",  "ben", "奔"),
    ("b", "ang", "bang","帮"),   ("b", "eng", "beng","崩"),   ("b", "ian", "bian","边"),
    ("b", "in",  "bin", "宾"),   ("b", "ing", "bing","冰"),   ("b", "iao", "biao","标"),
    ("b", "ie",  "bie", "憋"),
    # p 组
    ("p", "a",   "pa",  "趴"),   ("p", "o",   "po",  "坡"),   ("p", "i",   "pi",  "批"),
    ("p", "u",   "pu",  "扑"),   ("p", "ai",  "pai", "拍"),   ("p", "ei",  "pei", "胚"),
    ("p", "ao",  "pao", "抛"),   ("p", "ou",  "pou", "剖"),   ("p", "an",  "pan", "潘"),
    ("p", "en",  "pen", "喷"),   ("p", "ang", "pang","旁"),   ("p", "eng", "peng","烹"),
    ("p", "ian", "pian","偏"),   ("p", "in",  "pin", "拼"),   ("p", "ing", "ping","乒"),
    ("p", "iao", "piao","飘"),   ("p", "ie",  "pie", "撇"),
    # m 组
    ("m", "a",   "ma",  "妈"),   ("m", "o",   "mo",  "摸"),   ("m", "e",   "me",  "么"),
    ("m", "i",   "mi",  "咪"),   ("m", "u",   "mu",  "木"),   ("m", "ai",  "mai", "埋"),
    ("m", "ei",  "mei", "没"),   ("m", "ao",  "mao", "猫"),   ("m", "ou",  "mou", "谋"),
    ("m", "an",  "man", "蛮"),   ("m", "en",  "men", "门"),   ("m", "ang", "mang","忙"),
    ("m", "eng", "meng","蒙"),   ("m", "ian", "mian","棉"),   ("m", "in",  "min", "民"),
    ("m", "ing", "ming","明"),   ("m", "iao", "miao","喵"),   ("m", "iou", "miu", "谬"),
    ("m", "ie",  "mie", "灭"),
    # f 组
    ("f", "a",   "fa",  "发"),   ("f", "o",   "fo",  "佛"),   ("f", "u",   "fu",  "肤"),
    ("f", "ei",  "fei", "飞"),   ("f", "ou",  "fou", "否"),   ("f", "an",  "fan", "翻"),
    ("f", "en",  "fen", "分"),   ("f", "ang", "fang","方"),   ("f", "eng", "feng","风"),
    ("f", "iao", "fiao","(无此音)"),  # 不存在
    # d 组
    ("d", "a",   "da",  "搭"),   ("d", "e",   "de",  "得"),   ("d", "i",   "di",  "低"),
    ("d", "u",   "du",  "都"),   ("d", "ai",  "dai", "呆"),   ("d", "ei",  "dei", "得"),
    ("d", "ao",  "dao", "刀"),   ("d", "ou",  "dou", "兜"),   ("d", "an",  "dan", "单"),
    ("d", "ang", "dang","当"),   ("d", "eng", "deng","灯"),   ("d", "ong", "dong","东"),
    ("d", "ian", "dian","颠"),   ("d", "iao", "diao","雕"),   ("d", "iou", "diu", "丢"),
    ("d", "ie",  "die", "爹"),   ("d", "ing", "ding","丁"),   ("d", "uan", "duan","端"),
    ("d", "uei", "dui", "堆"),   ("d", "uen", "dun", "吨"),   ("d", "uo",  "duo", "多"),
    # t 组
    ("t", "a",   "ta",  "他"),   ("t", "e",   "te",  "特"),   ("t", "i",   "ti",  "梯"),
    ("t", "u",   "tu",  "突"),   ("t", "ai",  "tai", "胎"),   ("t", "ao",  "tao", "掏"),
    ("t", "ou",  "tou", "头"),   ("t", "an",  "tan", "贪"),   ("t", "ang", "tang","汤"),
    ("t", "eng", "teng","腾"),   ("t", "ong", "tong","通"),   ("t", "ian", "tian","天"),
    ("t", "iao", "tiao","挑"),   ("t", "ie",  "tie", "贴"),   ("t", "ing", "ting","听"),
    ("t", "uan", "tuan","团"),   ("t", "uei", "tui", "推"),   ("t", "uen", "tun", "吞"),
    ("t", "uo",  "tuo", "拖"),
    # n 组
    ("n", "a",   "na",  "那"),   ("n", "e",   "ne",  "呢"),   ("n", "i",   "ni",  "泥"),
    ("n", "u",   "nu",  "奴"),   ("n", "v",   "nv",  "女"),   ("n", "ai",  "nai", "奶"),
    ("n", "ei",  "nei", "内"),   ("n", "ao",  "nao", "脑"),   ("n", "ou",  "nou", "耨"),
    ("n", "an",  "nan", "南"),   ("n", "en",  "nen", "嫩"),   ("n", "ang", "nang","囊"),
    ("n", "eng", "neng","能"),   ("n", "ong", "nong","农"),   ("n", "ian", "nian","年"),
    ("n", "in",  "nin", "您"),   ("n", "iang","niang","娘"),  ("n", "ing", "ning","宁"),
    ("n", "iao", "niao","鸟"),   ("n", "iou", "niu", "妞"),   ("n", "ie",  "nie", "捏"),
    ("n", "uan", "nuan","暖"),   ("n", "uo",  "nuo", "挪"),
    # l 组
    ("l", "a",   "la",  "拉"),   ("l", "e",   "le",  "了"),   ("l", "i",   "li",  "哩"),
    ("l", "u",   "lu",  "噜"),   ("l", "v",   "lv",  "驴"),   ("l", "ai",  "lai", "来"),
    ("l", "ei",  "lei", "勒"),   ("l", "ao",  "lao", "捞"),   ("l", "ou",  "lou", "搂"),
    ("l", "an",  "lan", "兰"),   ("l", "ang", "lang","狼"),   ("l", "eng", "leng","冷"),
    ("l", "ong", "long","龙"),   ("l", "ian", "lian","连"),   ("l", "in",  "lin", "林"),
    ("l", "iang","liang","凉"),  ("l", "ing", "ling","零"),   ("l", "iao", "liao","撩"),
    ("l", "iou", "liu", "溜"),   ("l", "ie",  "lie", "列"),   ("l", "uan", "luan","乱"),
    ("l", "uen", "lun", "轮"),   ("l", "uo",  "luo", "啰"),   ("l", "ve",  "lve", "略"),
    ("l", "van", "lvan","(略)"),  # 书写为 lüan
    # g 组
    ("g", "a",   "ga",  "嘎"),   ("g", "e",   "ge",  "歌"),   ("g", "u",   "gu",  "姑"),
    ("g", "ai",  "gai", "该"),   ("g", "ei",  "gei", "给"),   ("g", "ao",  "gao", "高"),
    ("g", "ou",  "gou", "沟"),   ("g", "an",  "gan", "干"),   ("g", "en",  "gen", "根"),
    ("g", "ang", "gang","刚"),   ("g", "eng", "geng","更"),   ("g", "ong", "gong","工"),
    ("g", "ua",  "gua", "瓜"),   ("g", "uai", "guai","乖"),   ("g", "uan", "guan","关"),
    ("g", "uang","guang","光"),  ("g", "uei", "gui", "归"),   ("g", "uen", "gun", "棍"),
    ("g", "uo",  "guo", "锅"),
    # k 组
    ("k", "a",   "ka",  "咖"),   ("k", "e",   "ke",  "科"),   ("k", "u",   "ku",  "哭"),
    ("k", "ai",  "kai", "开"),   ("k", "ei",  "kei", "尅"),   ("k", "ao",  "kao", "考"),
    ("k", "ou",  "kou", "抠"),   ("k", "an",  "kan", "看"),   ("k", "en",  "ken", "肯"),
    ("k", "ang", "kang","康"),   ("k", "eng", "keng","坑"),   ("k", "ong", "kong","空"),
    ("k", "ua",  "kua", "夸"),   ("k", "uai", "kuai","快"),   ("k", "uan", "kuan","宽"),
    ("k", "uang","kuang","筐"),  ("k", "uei", "kui", "亏"),   ("k", "uen", "kun", "昆"),
    ("k", "uo",  "kuo", "扩"),
    # h 组
    ("h", "a",   "ha",  "哈"),   ("h", "e",   "he",  "喝"),   ("h", "u",   "hu",  "呼"),
    ("h", "ai",  "hai", "嗨"),   ("h", "ei",  "hei", "嘿"),   ("h", "ao",  "hao", "蒿"),
    ("h", "ou",  "hou", "齁"),   ("h", "an",  "han", "憨"),   ("h", "en",  "hen", "痕"),
    ("h", "ang", "hang","夯"),   ("h", "eng", "heng","哼"),   ("h", "ong", "hong","轰"),
    ("h", "ua",  "hua", "花"),   ("h", "uai", "huai","怀"),   ("h", "uan", "huan","欢"),
    ("h", "uang","huang","荒"),  ("h", "uei", "hui", "灰"),   ("h", "uen", "hun", "昏"),
    ("h", "uo",  "huo", "豁"),
    # j 组
    ("j", "i",   "ji",  "鸡"),   ("j", "ia",  "jia", "家"),   ("j", "ie",  "jie", "接"),
    ("j", "iao", "jiao","交"),   ("j", "iou", "jiu", "纠"),   ("j", "ian", "jian","坚"),
    ("j", "in",  "jin", "今"),   ("j", "iang","jiang","江"),  ("j", "ing", "jing","京"),
    ("j", "iong","jiong","窘"),  ("j", "v",   "ju",  "居"),   ("j", "ve",  "jue", "决"),
    ("j", "van", "juan","捐"),   ("j", "vn",  "jun", "军"),
    # q 组
    ("q", "i",   "qi",  "七"),   ("q", "ia",  "qia", "掐"),   ("q", "ie",  "qie", "切"),
    ("q", "iao", "qiao","敲"),   ("q", "iou", "qiu", "秋"),   ("q", "ian", "qian","千"),
    ("q", "in",  "qin", "亲"),   ("q", "iang","qiang","枪"),  ("q", "ing", "qing","轻"),
    ("q", "iong","qiong","穷"),  ("q", "v",   "qu",  "区"),   ("q", "ve",  "que", "缺"),
    ("q", "van", "quan","圈"),   ("q", "vn",  "qun", "群"),
    # x 组
    ("x", "i",   "xi",  "西"),   ("x", "ia",  "xia", "虾"),   ("x", "ie",  "xie", "些"),
    ("x", "iao", "xiao","消"),   ("x", "iou", "xiu", "休"),   ("x", "ian", "xian","先"),
    ("x", "in",  "xin", "心"),   ("x", "iang","xiang","香"),  ("x", "ing", "xing","星"),
    ("x", "iong","xiong","兄"),  ("x", "v",   "xu",  "需"),   ("x", "ve",  "xue", "学"),
    ("x", "van", "xuan","宣"),   ("x", "vn",  "xun", "勋"),
    # zh 组
    ("zh", "a",   "zha",  "扎"), ("zh", "e",   "zhe",  "遮"), ("zh", "u",   "zhu",  "猪"),
    ("zh", "i",   "zhi",  "知"), ("zh", "ai",  "zhai", "摘"), ("zh", "ei",  "zhei", "这"),
    ("zh", "ao",  "zhao", "招"), ("zh", "ou",  "zhou", "周"), ("zh", "an",  "zhan", "沾"),
    ("zh", "en",  "zhen", "真"), ("zh", "ang", "zhang","张"), ("zh", "eng", "zheng","争"),
    ("zh", "ong", "zhong","中"), ("zh", "ua",  "zhua", "抓"), ("zh", "uai", "zhuai","拽"),
    ("zh", "uan", "zhuan","专"), ("zh", "uang","zhuang","装"),("zh", "uei", "zhui", "追"),
    ("zh", "uen", "zhun", "谆"), ("zh", "uo",  "zhuo", "捉"),
    # ch 组
    ("ch", "a",   "cha",  "插"), ("ch", "e",   "che",  "车"), ("ch", "u",   "chu",  "出"),
    ("ch", "i",   "chi",  "吃"), ("ch", "ai",  "chai", "拆"), ("ch", "ao",  "chao", "超"),
    ("ch", "ou",  "chou", "抽"), ("ch", "an",  "chan", "掺"), ("ch", "en",  "chen", "琛"),
    ("ch", "ang", "chang","昌"), ("ch", "eng", "cheng","撑"), ("ch", "ong", "chong","充"),
    ("ch", "ua",  "chua", "欻"), ("ch", "uai", "chuai","揣"), ("ch", "uan", "chuan","穿"),
    ("ch", "uang","chuang","窗"),("ch", "uei", "chui", "吹"), ("ch", "uen", "chun", "春"),
    ("ch", "uo",  "chuo", "戳"),
    # sh 组
    ("sh", "a",   "sha",  "沙"), ("sh", "e",   "she",  "奢"), ("sh", "u",   "shu",  "书"),
    ("sh", "i",   "shi",  "诗"), ("sh", "ai",  "shai", "筛"), ("sh", "ei",  "shei", "谁"),
    ("sh", "ao",  "shao", "烧"), ("sh", "ou",  "shou", "收"), ("sh", "an",  "shan", "山"),
    ("sh", "en",  "shen", "深"), ("sh", "ang", "shang","商"), ("sh", "eng", "sheng","生"),
    ("sh", "ua",  "shua", "刷"), ("sh", "uai", "shuai","摔"), ("sh", "uan", "shuan","栓"),
    ("sh", "uang","shuang","双"),("sh", "uei", "shui", "水"), ("sh", "uen", "shun", "顺"),
    ("sh", "uo",  "shuo", "说"),
    # r 组
    ("r", "e",   "re",  "热"),   ("r", "u",   "ru",  "如"),   ("r", "i",   "ri",  "日"),
    ("r", "ao",  "rao", "饶"),   ("r", "ou",  "rou", "柔"),   ("r", "an",  "ran", "然"),
    ("r", "en",  "ren", "人"),   ("r", "ang", "rang","嚷"),   ("r", "eng", "reng","扔"),
    ("r", "ong", "rong","容"),   ("r", "ua",  "rua", "(挼)"), ("r", "uan", "ruan","软"),
    ("r", "uei", "rui", "锐"),   ("r", "uen", "run", "闰"),   ("r", "uo",  "ruo", "弱"),
    # z 组
    ("z", "a",   "za",  "匝"),   ("z", "e",   "ze",  "则"),   ("z", "u",   "zu",  "租"),
    ("z", "i",   "zi",  "资"),   ("z", "ai",  "zai", "栽"),   ("z", "ei",  "zei", "贼"),
    ("z", "ao",  "zao", "遭"),   ("z", "ou",  "zou", "邹"),   ("z", "an",  "zan", "簪"),
    ("z", "en",  "zen", "怎"),   ("z", "ang", "zang","脏"),   ("z", "eng", "zeng","增"),
    ("z", "ong", "zong","宗"),   ("z", "uan", "zuan","钻"),   ("z", "uei", "zui", "嘴"),
    ("z", "uen", "zun", "尊"),   ("z", "uo",  "zuo", "做"),
    # c 组
    ("c", "a",   "ca",  "擦"),   ("c", "e",   "ce",  "册"),   ("c", "u",   "cu",  "粗"),
    ("c", "i",   "ci",  "疵"),   ("c", "ai",  "cai", "猜"),   ("c", "ao",  "cao", "操"),
    ("c", "ou",  "cou", "凑"),   ("c", "an",  "can", "餐"),   ("c", "en",  "cen", "岑"),
    ("c", "ang", "cang","仓"),   ("c", "eng", "ceng","层"),   ("c", "ong", "cong","聪"),
    ("c", "uan", "cuan","蹿"),   ("c", "uei", "cui", "崔"),   ("c", "uen", "cun", "村"),
    ("c", "uo",  "cuo", "搓"),
    # s 组
    ("s", "a",   "sa",  "撒"),   ("s", "e",   "se",  "色"),   ("s", "u",   "su",  "苏"),
    ("s", "i",   "si",  "丝"),   ("s", "ai",  "sai", "塞"),   ("s", "ao",  "sao", "骚"),
    ("s", "ou",  "sou", "搜"),   ("s", "an",  "san", "三"),   ("s", "en",  "sen", "森"),
    ("s", "ang", "sang","桑"),   ("s", "eng", "seng","僧"),   ("s", "ong", "song","松"),
    ("s", "uan", "suan","酸"),   ("s", "uei", "sui", "虽"),   ("s", "uen", "sun", "孙"),
    ("s", "uo",  "suo", "梭"),
]

# 过滤掉不存在/不标准的音节
EXCLUDED_PINYIN = {"fiao", "rua"}
VALID_SYLLABLES = [(i, f, p, e) for i, f, p, e in SYLLABLE_MAP if p not in EXCLUDED_PINYIN]


def print_recording_guide():
    """打印录音指南。"""
    print("=" * 70)
    print("                      中文 WSOLA 声库 - 录音指南")
    print("=" * 70)
    print()
    print("【录音要求】")
    print("  - 采样率: 44100 Hz (推荐) 或 48000 Hz")
    print("  - 位深度: 16-bit")
    print("  - 声道: 单声道 (Mono)")
    print("  - 环境: 安静房间，减少混响")
    print("  - 距离: 嘴唇距麦克风约 15-20 cm")
    print("  - 语调: 全部用第一声（阴平，高平调 55）朗读")
    print("  - 音量: 保持稳定，避免爆音")
    print("  - 文件命名: 拼音.wav (如: ba.wav, zhong.wav)")
    print()
    print(f"【需要录音的音素总数: {len(VALID_SYLLABLES)} 个】")
    print()
    print("─" * 70)
    print("                      第一部分: 声母练习 (21个)")
    print("─" * 70)
    print("建议先练习以下声母发音，确保每个声母发音清晰准确：\n")
    groups: Dict[str, list] = {}
    for init in INITIALS:
        groups.setdefault(init.group, []).append(init)
    for grp, items in groups.items():
        print(f"  [{grp}]: ", end="")
        print("  ".join(f"{p.symbol}({p.example})" for p in items))
    print()
    print("─" * 70)
    print("                      第二部分: 完整音节录音清单")
    print("─" * 70)
    print()
    print("按声母分组，每组内按韵母排列。请按此顺序逐页录音：\n")

    # 按声母分组列出所有音节
    init_order = [i.symbol for i in INITIALS] + ["_zero"]
    syllables_by_initial: Dict[str, list] = {k: [] for k in init_order}

    for init_name, final_name, pinyin, example in VALID_SYLLABLES:
        syllables_by_initial.setdefault(init_name, []).append((pinyin, example))

    # 零声母
    zero_items = [(s, "") for s in ZERO_INITIAL_SYLLABLES]
    syllables_by_initial["_zero"] = zero_items

    total = 0
    for init in init_order:
        items = syllables_by_initial.get(init, [])
        if not items:
            continue
        if init == "_zero":
            print(f"\n{'='*50}")
            print(f"  ★ 零声母音节 ({len(items)} 个)")
            print(f"{'='*50}")
        else:
            print(f"\n{'='*50}")
            ini_obj = next((x for x in INITIALS if x.symbol == init), None)
            desc = f" - {ini_obj.description}" if ini_obj else ""
            print(f"  ★ 声母 [{init}]{desc} ({len(items)} 个)")
            print(f"{'='*50}")
        row = ""
        for i, (pinyin, example) in enumerate(items):
            label = f"{pinyin}({example})" if example else pinyin
            row += f"  {label:<18}"
            if (i + 1) % 3 == 0:
                print(row)
                row = ""
        if row:
            print(row)
        total += len(items)

    print()
    print("=" * 70)
    print(f"  总计需要录音: {total} 个音节")
    print(f"  建议分 5-8 次录完，每次约 50-80 个音节")
    print(f"  每个音节之间停顿约 0.5 秒，便于后期分割")
    print("=" * 70)


def get_all_pinyin() -> List[str]:
    """返回所有需要录音的拼音列表。"""
    result = []
    for init_name, final_name, pinyin, example in VALID_SYLLABLES:
        result.append(pinyin)
    result.extend(ZERO_INITIAL_SYLLABLES)
    return sorted(set(result))
