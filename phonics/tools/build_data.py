#!/usr/bin/env python3
"""Build phonics/data.js (word bank) and tools/clips.json (audio clip list).

Word bank is hand-written below, following common phonics rules
(short vowels, consonant blends/digraphs, long vowels). Real-word
pronunciations come from the open-source misaki US lexicon (us_gold.json);
nonsense ("alien") words and onset+vowel chunks use the rule tables below.

Usage:
  python3 build_data.py /path/to/us_gold.json
"""
import json
import random
import re
import sys
from pathlib import Path

from pypinyin import Style, pinyin

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

# ── phoneme tables (misaki US phoneme set used by Kokoro v1.0) ─────────────
ONSET_P = {
    "b": "b", "c": "k", "d": "d", "f": "f", "g": "ɡ", "h": "h", "j": "ʤ", "k": "k",
    "l": "l", "m": "m", "n": "n", "p": "p", "r": "ɹ", "s": "s", "t": "t", "v": "v",
    "w": "w", "y": "j", "z": "z",
    "sh": "ʃ", "ch": "ʧ", "th": "θ", "wh": "w",
    "bl": "bl", "cl": "kl", "fl": "fl", "gl": "ɡl", "pl": "pl", "sl": "sl",
    "br": "bɹ", "cr": "kɹ", "dr": "dɹ", "fr": "fɹ", "gr": "ɡɹ", "pr": "pɹ", "tr": "tɹ",
    "sk": "sk", "sm": "sm", "sn": "sn", "sp": "sp", "st": "st", "sw": "sw", "tw": "tw",
    "spr": "spɹ", "str": "stɹ", "thr": "θɹ",
}
VOWEL_P = {
    "a": "æ", "e": "ɛ", "i": "ɪ", "o": "ɑ", "u": "ʌ",
    "a_e": "A", "ai": "A", "ay": "A", "i_e": "I", "igh": "I",
    "o_e": "O", "oa": "O", "ee": "i", "ea": "i", "u_e": "u",
}
CODA_P = {
    "": "", "b": "b", "d": "d", "f": "f", "g": "ɡ", "k": "k", "l": "l", "m": "m",
    "n": "n", "p": "p", "s": "s", "t": "t", "v": "v", "x": "ks", "z": "z",
    "ck": "k", "sh": "ʃ", "tch": "ʧ", "ch": "ʧ", "th": "θ", "ng": "ŋ", "nk": "ŋk",
    "nd": "nd", "nt": "nt", "mp": "mp", "st": "st", "ll": "l", "ss": "s",
}
# u_e says "yoo" after these onsets, "oo" after the rest
U_E_YU = {"b", "c", "f", "g", "h", "k", "m", "p", "v"}


def rule_chunk(o, v):
    vp = VOWEL_P[v]
    if v == "u_e" and o in U_E_YU:
        vp = "ju"
    if vp.startswith("j"):
        return ONSET_P[o] + "jˈ" + vp[1:]
    return ONSET_P[o] + "ˈ" + vp


def rule_word(o, v, c):
    return rule_chunk(o, v) + CODA_P[c]


def spell(o, v, c):
    if "_" in v:  # magic e: a_e + k -> ake
        return o + v[0] + c + "e"
    return o + v + c


# ── modes ──────────────────────────────────────────────────────────────────
MODES = {
    "short": {
        "name": "短母音",
        "onsets": "b c d f g h j k l m n p r s t v w y z",
        "vowels": "a e i o u",
        "codas": "b d g m n p s t x",
        "words": """
cat c a t 🐱 貓
bat b a t 🦇 蝙蝠
hat h a t 👒 帽子
rat r a t 🐀 老鼠
fan f a n 🪭 扇子
man m a n 👨 男人
can c a n 🥫 罐頭
pan p a n 🍳 平底鍋
van v a n 🚐 廂型車
bag b a g 👜 包包
tag t a g 🏷️ 標籤
map m a p 🗺️ 地圖
cap c a p 🧢 棒球帽
nap n a p 😴 小睡
jam j a m 🍓 果醬
ham h a m 🍖 火腿
yam y a m 🍠 地瓜
dad d a d 🧔 爸爸
sad s a d 😢 難過
mad m a d 😠 生氣
cab c a b 🚕 計程車
lab l a b 🧪 實驗室
wax w a x 🕯️ 蠟
gas g a s ⛽ 汽油
tap t a p 🚰 水龍頭
bed b e d 🛏️ 床
red r e d 🔴 紅色
ten t e n 🔟 十
hen h e n 🐔 母雞
pen p e n 🖊️ 筆
net n e t 🥅 網子
jet j e t ✈️ 噴射機
pet p e t 🐹 寵物
vet v e t 🩺 獸醫
wet w e t 💦 溼的
leg l e g 🦵 腿
web w e b 🕸️ 蜘蛛網
yes y e s ✅ 是的
beg b e g 🙏 拜託
pig p i g 🐷 豬
big b i g 🐘 大的
dig d i g ⛏️ 挖
wig w i g 💇 假髮
pin p i n 📍 圖釘
bin b i n 🗑️ 垃圾桶
fin f i n 🦈 魚鰭
win w i n 🏆 贏
kit k i t 🧰 工具組
sit s i t 🪑 坐
hit h i t 🥊 打
lip l i p 👄 嘴唇
zip z i p 🤐 拉鍊
six s i x 6️⃣ 六
fix f i x 🔧 修理
mix m i x 🥣 混合
bib b i b 👶 圍兜
kid k i d 🧒 小孩
lid l i d 🫙 蓋子
sip s i p 🥤 小口喝
pit p i t 🍑 果核
dog d o g 🐶 狗
log l o g 🪵 木頭
hog h o g 🐗 野豬
jog j o g 🏃 慢跑
fog f o g 🌫️ 霧
box b o x 📦 箱子
fox f o x 🦊 狐狸
mop m o p 🧹 拖把
top t o p 🔝 頂端
hop h o p 🐸 跳
pot p o t 🍲 鍋子
hot h o t 🔥 熱的
dot d o t ⚫ 點
rod r o d 🎣 釣竿
mom m o m 👩 媽媽
job j o b 💼 工作
cop c o p 👮 警察
pop p o p 🎈 啵一聲
cob c o b 🌽 玉米棒
sun s u n ☀️ 太陽
run r u n 🏃‍♀️ 跑
fun f u n 🎉 好玩
bun b u n 🥯 小圓麵包
bus b u s 🚌 公車
bug b u g 🐛 蟲
hug h u g 🤗 抱抱
mug m u g ☕ 馬克杯
tub t u b 🛁 浴缸
cub c u b 🐻 小熊
nut n u t 🥜 堅果
hut h u t 🛖 小屋
cut c u t ✂️ 剪
gum g u m 🍬 口香糖
cup c u p 🥤 杯子
pup p u p 🐕 小狗
mud m u d 🟤 泥巴
jug j u g 🫗 水壺
yum y u m 😋 好好吃
sub s u b 🥪 潛艇堡
bud b u d 🌷 花苞
tug t u g 🪢 拉
hum h u m 🎵 哼歌
ram r a m 🐏 公羊
dam d a m 🦫 水壩
wag w a g 🦮 搖尾巴
zap z a p ⚡ 電一下
mat m a t 🧘 墊子
fax f a x 📠 傳真
bad b a d 👎 壞的
yap y a p 🐩 汪汪叫
wed w e d 💒 結婚
keg k e g 🛢️ 小桶子
yen y e n 💴 日圓
rib r i b 🦴 肋骨
dip d i p 🫕 沾醬
rim r i m 🏀 籃框
dim d i m 🔅 暗暗的
fit f i t 💪 健康的
rot r o t 🤢 腐爛
jot j o t ✏️ 記下來
sob s o b 😭 啜泣
cod c o d 🐟 鱈魚
pod p o d 🫛 豆莢
sum s u m ➕ 總和
rub r u b 🧼 搓一搓
tux t u x 🤵 燕尾服
""",
    },
    "blend": {
        "name": "子音組合",
        "onsets": "b c d f h j k l m n p r s t v w y sh ch th wh bl cl fl gl pl sl br cr dr fr gr pr tr sk sm sn sp st sw tw",
        "vowels": "a e i o u",
        "codas": "b d g m n p t ck sh tch th ng nk nd nt mp st ll ss",
        "words": """
ship sh i p 🚢 船
shop sh o p 🏪 商店
shell sh e ll 🐚 貝殼
shut sh u t 🚪 關上
chip ch i p 🍟 薯條
chick ch i ck 🐥 小雞
chop ch o p 🪓 砍
chess ch e ss ♟️ 西洋棋
check ch e ck ✔️ 打勾
chat ch a t 💬 聊天
thick th i ck 📚 厚的
think th i nk 🤔 想一想
thank th a nk 🙏 謝謝
when wh e n ⏰ 什麼時候
fish f i sh 🐟 魚
dish d i sh 🍽️ 盤子
wish w i sh 🌠 許願
cash c a sh 💵 現金
brush br u sh 🪥 刷子
crash cr a sh 💥 撞
flash fl a sh 📸 閃光
trash tr a sh 🗑️ 垃圾
duck d u ck 🦆 鴨子
sock s o ck 🧦 襪子
rock r o ck 🪨 石頭
lock l o ck 🔒 鎖
clock cl o ck 🕰️ 時鐘
truck tr u ck 🚚 卡車
black bl a ck ⚫ 黑色
brick br i ck 🧱 磚塊
stick st i ck 🥢 棍子
snack sn a ck 🍪 點心
neck n e ck 🦒 脖子
kick k i ck ⚽ 踢
sick s i ck 🤒 生病
pack p a ck 🎒 打包
witch w i tch 🧙‍♀️ 女巫
switch sw i tch 🎚️ 開關
catch c a tch ⚾ 接住
math m a th 🔢 數學
bath b a th 🛁 洗澡
path p a th 🛤️ 小路
moth m o th 🦋 飛蛾
cloth cl o th 🧣 布
ring r i ng 💍 戒指
king k i ng 🤴 國王
wing w i ng 🪽 翅膀
sing s i ng 🎤 唱歌
long l o ng 📏 長的
song s o ng 🎵 歌
bring br i ng 🎁 帶來
pink p i nk 🌸 粉紅色
drink dr i nk 🥤 喝
sink s i nk 🚰 水槽
wink w i nk 😉 眨眼
bank b a nk 🏦 銀行
skunk sk u nk 🦨 臭鼬
trunk tr u nk 🐘 象鼻
hand h a nd ✋ 手
sand s a nd 🏖️ 沙子
band b a nd 🎸 樂團
pond p o nd 🏞️ 池塘
wind w i nd 🌬️ 風
tent t e nt ⛺ 帳篷
plant pl a nt 🪴 植物
mint m i nt 🌿 薄荷
print pr i nt 🖨️ 列印
lamp l a mp 💡 檯燈
camp c a mp 🏕️ 露營
jump j u mp 🤸 跳
stamp st a mp 📮 郵票
nest n e st 🪺 鳥巢
vest v e st 🦺 背心
best b e st 🥇 最好的
fist f i st ✊ 拳頭
bell b e ll 🔔 鈴鐺
doll d o ll 🪆 娃娃
hill h i ll ⛰️ 小山
smell sm e ll 👃 聞
dress dr e ss 👗 洋裝
glass gl a ss 🥛 玻璃杯
grass gr a ss 🌱 草
kiss k i ss 😘 親親
flag fl a g 🚩 旗子
frog fr o g 🐸 青蛙
drum dr u m 🥁 鼓
crab cr a b 🦀 螃蟹
clap cl a p 👏 拍手
plug pl u g 🔌 插頭
sled sl e d 🛷 雪橇
spin sp i n 🌀 旋轉
stop st o p 🛑 停
step st e p 👣 腳步
swim sw i m 🏊 游泳
trap tr a p 🪤 陷阱
grin gr i n 😁 咧嘴笑
plan pl a n 📝 計畫
glad gl a d 😊 高興
drop dr o p 💧 水滴
twin tw i n 👯 雙胞胎
skip sk i p ⏭️ 跳過
shot sh o t 💉 打針
shock sh o ck 😱 嚇一跳
chimp ch i mp 🐵 黑猩猩
chill ch i ll 🥶 好冷
champ ch a mp 🏅 冠軍
lick l i ck 👅 舔
sack s a ck 🛍️ 大袋子
peck p e ck 🐦 啄
dock d o ck ⚓ 碼頭
flock fl o ck 🐑 一群羊
stack st a ck 🥞 一疊
crack cr a ck 🥚 裂開
trick tr i ck 🎩 把戲
click cl i ck 🖱️ 點一下
luck l u ck 🍀 運氣
puck p u ck 🏒 冰球
buck b u ck 🦌 公鹿
stuck st u ck 😣 卡住了
mash m a sh 🥔 搗成泥
hush h u sh 🤫 噓
blush bl u sh ☺️ 臉紅
flush fl u sh 🚽 沖馬桶
patch p a tch 🩹 補丁
fetch f e tch 🎾 撿回來
sketch sk e tch ✏️ 素描
stitch st i tch 🪡 縫
hutch h u tch 🐰 兔籠
crutch cr u tch 🩼 柺杖
hatch h a tch 🐣 孵出來
broth br o th 🍲 高湯
fang f a ng 🧛 尖牙
hang h a ng 🪝 掛起來
sting st i ng 🐝 叮
lung l u ng 🫁 肺
rink r i nk ⛸️ 溜冰場
clink cl i nk 🥂 乾杯
dunk d u nk 🏀 灌籃
plank pl a nk 🪵 木板
prank pr a nk 😜 惡作劇
send s e nd 📤 寄出
stand st a nd 🧍 站
blond bl o nd 👱 金髮
spend sp e nd 💸 花錢
hunt h u nt 🏹 打獵
bump b u mp 🤕 撞到
ramp r a mp 🛹 斜坡
rest r e st 😌 休息
test t e st 💯 考試
list l i st 📋 清單
crust cr u st 🍕 餅皮
lost l o st 🧭 迷路
frost fr o st ❄️ 霜
fast f a st 🏎️ 快的
blast bl a st 🚀 發射
pill p i ll 💊 藥丸
spill sp i ll 🫗 打翻
tell t e ll 🗣️ 告訴
yell y e ll 📢 大叫
spell sp e ll 🔤 拼字
skull sk u ll 💀 頭骨
boss b o ss 👔 老闆
floss fl o ss 🦷 牙線
cross cr o ss ❌ 叉叉
class cl a ss 🏫 班級
brass br a ss 🎺 銅管樂器
hiss h i ss 🐍 嘶嘶叫
press pr e ss 👇 按
club cl u b ♣️ 社團
clam cl a m 🦪 蛤蜊
tram tr a m 🚋 電車
snap sn a p 🫰 彈手指
trip tr i p 🧳 旅行
slip sl i p 🍌 滑倒
clip cl i p 📎 迴紋針
spot sp o t 🐞 斑點
snot sn o t 🤧 鼻涕
""",
    },
    "long": {
        "name": "長母音",
        "onsets": "b c d f g h j k l m n p r s t v w sh ch th wh bl cl fl gl pl sl br cr dr fr gr pr tr sk sm sn sp st sw spr str thr",
        "vowels": "a_e ai ay i_e igh o_e oa ee ea u_e",
        "codas": "- b d f k l m n p s t v z ch th st nt",
        "words": """
cake c a_e k 🎂 蛋糕
gate g a_e t 🚪 大門
lake l a_e k 🏞️ 湖
game g a_e m 🎮 遊戲
name n a_e m 📛 名字
cave c a_e v 🕳️ 山洞
wave w a_e v 🌊 海浪
plane pl a_e n ✈️ 飛機
snake sn a_e k 🐍 蛇
grape gr a_e p 🍇 葡萄
skate sk a_e t ⛸️ 溜冰
plate pl a_e t 🍽️ 盤子
date d a_e t 📅 日期
bake b a_e k 🧁 烘焙
whale wh a_e l 🐋 鯨魚
shape sh a_e p 🔷 形狀
flame fl a_e m 🔥 火焰
cape c a_e p 🦸 披風
vase v a_e s 🏺 花瓶
rain r ai n 🌧️ 雨
train tr ai n 🚆 火車
snail sn ai l 🐌 蝸牛
tail t ai l 🐒 尾巴
mail m ai l 📬 信件
nail n ai l 💅 指甲
paint p ai nt 🎨 畫畫
sail s ai l ⛵ 航行
chain ch ai n ⛓️ 鏈子
brain br ai n 🧠 大腦
wait w ai t ⏳ 等待
day d ay - ☀️ 白天
play pl ay - 🧸 玩
say s ay - 💬 說
hay h ay - 🌾 乾草
pay p ay - 💳 付錢
gray gr ay - 🩶 灰色
spray spr ay - 🧴 噴霧
bike b i_e k 🚲 腳踏車
kite k i_e t 🪁 風箏
five f i_e v 5️⃣ 五
nine n i_e n 9️⃣ 九
pine p i_e n 🌲 松樹
line l i_e n ➖ 線
hide h i_e d 🙈 躲起來
ride r i_e d 🏇 騎
slide sl i_e d 🛝 溜滑梯
smile sm i_e l 😃 微笑
time t i_e m ⏰ 時間
dime d i_e m 🪙 硬幣
white wh i_e t ⚪ 白色
drive dr i_e v 🚗 開車
bride br i_e d 👰 新娘
prize pr i_e z 🏆 獎品
hike h i_e k 🥾 健行
wipe w i_e p 🧽 擦
stripe str i_e p 🦓 條紋
night n igh t 🌙 晚上
light l igh t 💡 燈光
right r igh t 👉 右邊
high h igh - ⬆️ 高的
sigh s igh - 😮‍💨 嘆氣
fight f igh t 🥊 打架
bright br igh t 🌟 明亮的
flight fl igh t 🛫 飛行
home h o_e m 🏠 家
bone b o_e n 🦴 骨頭
rope r o_e p 🪢 繩子
nose n o_e s 👃 鼻子
rose r o_e s 🌹 玫瑰
hole h o_e l ⛳ 洞
cone c o_e n 🍦 甜筒
stone st o_e n 🪨 石頭
globe gl o_e b 🌍 地球儀
smoke sm o_e k 💨 煙
note n o_e t 🎵 音符
joke j o_e k 😂 笑話
stove st o_e v svg:stove 爐子
vote v o_e t 🗳️ 投票
throne thr o_e n 👑 王座
boat b oa t 🚤 小船
goat g oa t 🐐 山羊
coat c oa t 🧥 外套
road r oa d 🛣️ 馬路
toad t oa d 🐸 蟾蜍
soap s oa p 🧼 肥皂
coach c oa ch 🧑‍🏫 教練
toast t oa st 🍞 吐司
float fl oa t 🛟 漂浮
foam f oa m 🫧 泡沫
tree tr ee - 🌳 樹
bee b ee - 🐝 蜜蜂
see s ee - 👀 看
feet f ee t 🦶 腳
sheep sh ee p 🐑 綿羊
jeep j ee p 🚙 吉普車
sleep sl ee p 😴 睡覺
green gr ee n 🟢 綠色
seed s ee d 🌱 種子
week w ee k 🗓️ 一週
peel p ee l 🍌 剝皮
wheel wh ee l 🛞 輪子
teeth t ee th 🦷 牙齒
three thr ee - 3️⃣ 三
free fr ee - 🆓 免費
sweet sw ee t 🍬 甜的
street str ee t 🏙️ 街道
sea s ea - 🏝️ 大海
tea t ea - 🍵 茶
pea p ea - 🫛 豌豆
leaf l ea f 🍃 葉子
meat m ea t 🥩 肉
beach b ea ch 🏖️ 海灘
peach p ea ch 🍑 桃子
read r ea d 📖 閱讀
seal s ea l 🦭 海豹
team t ea m 👥 隊伍
dream dr ea m 💭 夢
bean b ea n 🫘 豆子
clean cl ea n 🧹 乾淨的
steam st ea m ♨️ 蒸氣
cute c u_e t 🥰 可愛的
cube c u_e b 🧊 方塊
tube t u_e b 🧪 管子
mule m u_e l 🫏 騾子
flute fl u_e t 🪈 長笛
rule r u_e l 📏 規則
dune d u_e n 🏜️ 沙丘
tune t u_e n 🎶 曲調
mute m u_e t 🔇 靜音
rake r a_e k 🍂 耙子
make m a_e k 🛠️ 做
wake w a_e k 🌅 醒來
shake sh a_e k 🥤 奶昔
flake fl a_e k ❄️ 雪花
same s a_e m 🟰 一樣的
frame fr a_e m 🖼️ 相框
mane m a_e n 🦁 鬃毛
crane cr a_e n 🏗️ 起重機
cane c a_e n 🦯 手杖
brave br a_e v 🛡️ 勇敢的
shave sh a_e v 🪒 刮鬍子
crate cr a_e t 📦 木箱
grade gr a_e d 🅰️ 成績
shade sh a_e d ⛱️ 陰涼處
spade sp a_e d ♠️ 黑桃
blade bl a_e d 🔪 刀刃
safe s a_e f 🔐 安全的
sale s a_e l 🏷️ 特價
maze m a_e z 🌀 迷宮
graze gr a_e z 🐄 吃草
pail p ai l 🪣 水桶
hail h ai l 🌨️ 冰雹
pain p ai n 🤕 痛
drain dr ai n 🚰 排水孔
grain gr ai n 🍚 穀物
saint s ai nt 😇 聖人
bait b ai t 🪱 魚餌
braid br ai d 👧 辮子
lay l ay - 🥚 下蛋
jay j ay - 🐦 松鴉
pray pr ay - 🙏 禱告
stray str ay - 🐈 流浪
vine v i_e n 🌿 藤蔓
shine sh i_e n ✨ 發光
fine f i_e n 👌 很好
tile t i_e l 🔲 磁磚
file f i_e l 📁 檔案
bite b i_e t 😬 咬
sprite spr i_e t 🧚 小精靈
chime ch i_e m 🎐 風鈴
ripe r i_e p 🥭 成熟的
like l i_e k 👍 喜歡
spike sp i_e k 🌵 尖刺
wide w i_e d ↔️ 寬的
glide gl i_e d 🪂 滑翔
dive d i_e v 🤿 潛水
hive h i_e v 🍯 蜂窩
size s i_e z 📐 尺寸
wise w i_e s 🦉 聰明的
sight s igh t 👁️ 視力
fright fr igh t 😱 驚嚇
thigh th igh - 🍗 大腿
doze d o_e z 😪 打瞌睡
hope h o_e p 🌈 希望
slope sl o_e p ⛷️ 斜坡
poke p o_e k ☝️ 戳
broke br o_e k 💔 壞掉了
code c o_e d 💻 程式碼
clove cl o_e v 🧄 一瓣蒜
goal g oa l 🥅 球門
foal f oa l 🐴 小馬
groan gr oa n 😩 唉唉叫
soak s oa k 🛀 泡澡
moat m oa t 🏰 護城河
peep p ee p 🐥 吱吱叫
steep st ee p ⛰️ 陡峭的
seek s ee k 🔍 尋找
peek p ee k 🫣 偷看
cheek ch ee k 😊 臉頰
leek l ee k 🥬 青蒜
heel h ee l 👠 腳跟
reel r ee l 🎣 捲線器
steel st ee l 🔩 鋼鐵
teen t ee n 🧑 青少年
feed f ee d 🍼 餵
speed sp ee d 🏎️ 速度
bleed bl ee d 🩸 流血
reef r ee f 🪸 珊瑚礁
sheet sh ee t 🛏️ 床單
greet gr ee t 👋 打招呼
beef b ee f 🍖 牛肉
mean m ea n 😠 兇的
beak b ea k 🦜 鳥嘴
leak l ea k 💧 漏水
peak p ea k 🏔️ 山頂
speak sp ea k 🗣️ 說話
sneak sn ea k 🥷 偷偷溜
heal h ea l 🩹 痊癒
meal m ea l 🍱 一餐
steal st ea l 🦹 偷
beam b ea m 🔦 光束
leap l ea p 🦘 跳躍
cheap ch ea p 💲 便宜的
seat s ea t 💺 座位
beat b ea t 🥁 打拍子
treat tr ea t 🍭 點心
bead b ea d 📿 珠子
beast b ea st 👹 野獸
rude r u_e d 😤 沒禮貌
plume pl u_e m 🪶 羽毛
""",
    },
}

VOWEL_HINT = {
    "a": "🍎 apple", "e": "🥚 egg", "i": "🐛 insect", "o": "🐙 octopus", "u": "☂️ umbrella",
    "a_e": "魔法 e", "i_e": "魔法 e", "o_e": "魔法 e", "u_e": "魔法 e",
    "ai": "長音 a", "ay": "長音 a", "ee": "長音 e", "ea": "長音 e",
    "oa": "長音 o", "igh": "長音 i",
}

# pypinyin gets a few readings wrong in these short phrases
ZHUYIN_FIX = {
    "長笛": ["ㄔㄤˊ", "ㄉㄧˊ"], "長的": ["ㄔㄤˊ", "˙ㄉㄜ"], "爸爸": ["ㄅㄚˋ", "˙ㄅㄚ"],
    "媽媽": ["ㄇㄚ", "˙ㄇㄚ"], "謝謝": ["ㄒㄧㄝˋ", "˙ㄒㄧㄝ"], "娃娃": ["ㄨㄚˊ", "˙ㄨㄚ"],
    "乾草": ["ㄍㄢ", "ㄘㄠˇ"], "乾淨的": ["ㄍㄢ", "ㄐㄧㄥˋ", "˙ㄉㄜ"], "睡覺": ["ㄕㄨㄟˋ", "ㄐㄧㄠˋ"],
    "乾杯": ["ㄍㄢ", "ㄅㄟ"], "流血": ["ㄌㄧㄡˊ", "ㄒㄩㄝˋ"], "便宜的": ["ㄆㄧㄢˊ", "ㄧˊ", "˙ㄉㄜ"],
    "縫": ["ㄈㄥˊ"], "銅管樂器": ["ㄊㄨㄥˊ", "ㄍㄨㄢˇ", "ㄩㄝˋ", "ㄑㄧˋ"],
}
# misaki lexicon reading we do not want for teaching the rule
PH_FIX = {"catch": "kˈæʧ"}

# sound patterns never offered as nonsense words (rude or slang look-alikes)
BLOCK_SOUNDS = ["fʌk", "fʌʧ", "dɪk", "kɑk", "kʌm", "ʃɪt", "ʃIt", "nɪɡ", "fæɡ", "tɪt", "pɪs", "sɛks",
                "kʌnt", "bɪʧ", "slʌt", "hO", "ɹAp", "æs", "pʊs", "pʌs", "ʤIv", "pu", "pup",
                "ɡA", "kʊk", "wɛʧ", "ʃæɡ", "ʃɑɡ", "bʊb", "sʌks", "kæk", "dɑk", "dIk", "fɑɡ", "pIs", "ʃʌt"]


def norm_ph(p):
    return p.replace("ˈ", "").replace("ˌ", "").replace("ɔ", "ɑ")


def zhuyin(text):
    if text in ZHUYIN_FIX:
        return [[ch, z] for ch, z in zip(text, ZHUYIN_FIX[text])]
    out = []
    for ch, py in zip(text, pinyin(text, style=Style.BOPOMOFO, heteronym=False)):
        z = py[0]
        if z.endswith("˙"):  # Taiwan style puts the light-tone dot first
            z = "˙" + z[:-1]
        out.append([ch, z])
    return out


def load_prev_aliens():
    f = ROOT / "data.js"
    if not f.exists():
        return {}
    d = json.loads(f.read_text(encoding="utf-8").split("=", 1)[1].strip().rstrip(";"))
    return {m: {a["w"] for a in v["aliens"]} for m, v in d["modes"].items()}


PREV_ALIENS = {}


def main():
    global PREV_ALIENS
    PREV_ALIENS = load_prev_aliens()
    gold = json.load(open(sys.argv[1], encoding="utf-8"))
    lex = {}
    for w, p in gold.items():
        if isinstance(p, dict):
            p = p.get("DEFAULT") or next(iter(p.values()))
        if isinstance(p, str):
            lex[w.lower()] = p
    real_sounds = {norm_ph(p) for p in lex.values() if p}
    rng = random.Random(20261217)

    data = {"modes": {}, "vowelHint": VOWEL_HINT}
    clips = {}  # mode -> {phoneme: "w"|"c"}
    all_real_sounds = set()
    report = []

    for mode, m in MODES.items():
        onsets = m["onsets"].split()
        vowels = m["vowels"].split()
        codas = ["" if c == "-" else c for c in m["codas"].split()]
        words = []
        for line in m["words"].strip().splitlines():
            parts = line.split()
            w, o, v, c, emoji = parts[:5]
            zh = " ".join(parts[5:])
            o = o.rstrip("?")
            c = "" if c == "-" else c
            assert o in onsets, (mode, w, o)
            assert v in vowels, (mode, w, v)
            assert c in codas, (mode, w, c)
            assert spell(o, v, c) == w, (mode, w, spell(o, v, c))
            rule = rule_word(o, v, c)
            lp = PH_FIX.get(w) or lex.get(w)
            if lp is None:
                report.append(f"NOT IN LEXICON {w}: using {rule}")
                lp = rule
            cp = CODA_P[c]
            if mode != "long" and c in ("s",) and lp.endswith("z"):
                cp = "z"
            if lp.endswith("z") and c == "s":
                cp = "z"
            if cp and not lp.endswith(cp):
                report.append(f"CODA MISMATCH {w}: lex={lp} coda={cp}; using rule {rule}")
                lp = rule
            chunk = lp[: len(lp) - len(cp)] if cp else lp
            if norm_ph(lp) != norm_ph(rule):
                report.append(f"diff {w}: lex={lp} rule={rule}")
            words.append({"w": w, "o": o, "v": v, "c": c, "e": emoji, "zh": zh,
                          "zy": zhuyin(zh), "p": lp, "k": chunk})
            all_real_sounds.add(norm_ph(lp))
        m["_parsed"] = (onsets, vowels, codas, words)

    for mode, m in MODES.items():
        onsets, vowels, codas, words = m["_parsed"]
        real_spell = {w["w"] for w in words}
        cands = []
        for o in onsets:
            for v in vowels:
                if o in ("c", "g") and v[0] in "ei":
                    continue  # soft c / g
                if o == "wh" and v.startswith("o"):
                    continue
                for c in codas:
                    if v in ("a_e", "i_e", "o_e", "u_e") and len(c) != 1:
                        continue
                    if v == "ay" and c:
                        continue
                    if v == "igh" and c not in ("", "t"):
                        continue
                    if v in ("ai", "oa", "u_e") and not c:
                        continue
                    if mode == "short" and o == "k" and v in ("a", "o", "u"):
                        continue
                    sp = spell(o, v, c)
                    ph = rule_word(o, v, c)
                    n = norm_ph(ph)
                    if sp in lex or sp in real_spell:
                        continue
                    if n in real_sounds or n in all_real_sounds:
                        continue
                    if any(b in n for b in BLOCK_SOUNDS):
                        continue
                    cands.append({"w": sp, "o": o, "v": v, "c": c, "p": ph, "k": rule_chunk(o, v)})
        rng.shuffle(cands)
        # spread picks over vowels evenly
        want = {"short": 120, "blend": 150, "long": 150}[mode]
        by_v = {}
        for cd in cands:
            by_v.setdefault(cd["v"], []).append(cd)
        aliens, used_o = [], {}
        keep = PREV_ALIENS.get(mode, set())
        for v in vowels:
            for cd in [d for d in by_v.get(v, []) if d["w"] in keep]:
                by_v[v].remove(cd)
                aliens.append(cd)
                used_o[cd["o"]] = used_o.get(cd["o"], 0) + 1
        while len(aliens) < want and any(by_v.values()):
            for v in vowels:
                lst = by_v.get(v) or []
                if not lst:
                    continue
                # prefer onsets used least so far
                lst.sort(key=lambda d: used_o.get(d["o"], 0))
                cd = lst.pop(0)
                used_o[cd["o"]] = used_o.get(cd["o"], 0) + 1
                aliens.append(cd)
                if len(aliens) >= want:
                    break
        aliens.sort(key=lambda d: (vowels.index(d["v"]), d["w"]))

        def seg(t, table):
            return {"t": t, "p": table[t]}

        data["modes"][mode] = {
            "name": m["name"],
            "onsets": [seg(o, ONSET_P) for o in onsets],
            "vowels": [seg(v, VOWEL_P) for v in vowels],
            "codas": [seg(c, CODA_P) for c in codas],
            "words": words,
            "aliens": aliens,
        }
        cl = {}
        for w in words + aliens:
            cl[w["p"]] = 1
            cl[w["k"]] = 1
        clips[mode] = sorted(cl)
        report.append(f"{mode}: {len(words)} real, {len(aliens)} alien (of {len(cands)}), {len(cl)} clips")

    data["uYu"] = sorted(U_E_YU)
    js = "/* 自然發音轉盤 字庫（由 tools/build_data.py 產生）*/\nwindow.PHONICS_DATA = " + \
        json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (ROOT / "data.js").write_text(js, encoding="utf-8")
    (HERE / "clips.json").write_text(json.dumps(clips, ensure_ascii=False, indent=0), encoding="utf-8")
    print("\n".join(report))


if __name__ == "__main__":
    main()
