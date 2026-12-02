import { useTranslation } from "react-i18next";
import { motion } from "framer-motion";
import { Plus, Check } from "lucide-react";
import { useState } from "react";
import { NorenDivider } from "./decorative";
import { useCart } from "@/context/CartContext";

import orchestraImg from "@assets/hn_orchestra_ocean.jpg";
import ninjaBombImg from "@assets/hn_ninja_bomb.jpg";
import shinobiRollsImg from "@assets/hn_shinobi_rolls.jpg";

type Lang = "en" | "zh" | "ja";
type Loc = Record<Lang, string>;

type FeaturedItem = {
  id: string;
  image: string;
  name: Loc;
  desc: Loc;
  price: string;
  priceNum: number;
  tag?: "popular" | "new";
};

type MenuRow = {
  id: string;
  name: Loc;
  note?: Loc;
  price?: string;
  priceNum?: number;
};

type MenuSectionData = {
  title: Loc;
  rows: MenuRow[];
};

const FEATURED: FeaturedItem[] = [
  {
    image: orchestraImg,
    price: "$30",
    priceNum: 30,
    tag: "popular",
    id: "orchestra-of-the-ocean",
    name: { en: "Orchestra of the Ocean", zh: "海洋交响盛碗", ja: "オーケストラ・オブ・ジ・オーシャン" },
    desc: {
      en: "Salmon, maguro, hamachi, ikura and shrimp over seasoned rice, finished with edible flowers from Japan.",
      zh: "三文鱼、金枪鱼、鰤鱼、三文鱼籽与鲜虾铺在调味米饭上，点缀日本进口食用花。",
      ja: "サーモン・マグロ・ハマチ・いくら・海老を酢飯に盛り、日本の食用花を添えた贅沢な一杯。",
    },
  },
  {
    image: ninjaBombImg,
    price: "$17",
    priceNum: 17,
    tag: "popular",
    id: "ninja-bomb",
    name: { en: "Ninja Bomb", zh: "忍者爆弹碗", ja: "ニンジャボム" },
    desc: {
      en: "Salmon and crunchy shrimp tempura with tobiko, shredded nori, sesame and cucumber over rice.",
      zh: "三文鱼配酥脆炸虾天妇罗，加飞鱼籽、海苔丝、芝麻与黄瓜，铺在米饭上。",
      ja: "サーモンとサクサク海老天に、とびこ・刻み海苔・胡麻・胡瓜をのせた丼。",
    },
  },
  {
    image: shinobiRollsImg,
    price: "$11",
    priceNum: 11,
    tag: "new",
    id: "shinobi-rolls",
    name: { en: "Shinobi Rolls", zh: "忍卷拼盘", ja: "忍ロール" },
    desc: {
      en: "Uncut pinch-by-hand rolls drizzled with spicy mayo and furikake — 8 pieces, made to share.",
      zh: "手捏不切寿司卷，淋上香辣蛋黄酱与日式香松——每份 8 件，适合分享。",
      ja: "手でつまむアンカット・ロール。スパイシーマヨとふりかけ仕上げ、8ピース。",
    },
  },
];

const SECTIONS: MenuSectionData[] = [
  {
    title: { en: "Appetizers", zh: "前菜", ja: "前菜" },
    rows: [
      { id: "soup-of-the-day", name: { en: "Soup of the Day", zh: "今日例汤", ja: "本日のスープ" }, note: { en: "Fresh daily soup", zh: "每日新鲜现做", ja: "毎日新鮮なスープ" }, price: "$8", priceNum: 8 },
      { id: "miso-soup", name: { en: "Miso Soup", zh: "味噌汤", ja: "味噌汁" }, price: "$6", priceNum: 6 },
      { id: "inari-sushi", name: { en: "Inari Sushi", zh: "稻荷寿司", ja: "いなり寿司" }, note: { en: "4 pcs", zh: "4 件", ja: "4貫" }, price: "$10", priceNum: 10 },
      { id: "edamame", name: { en: "Edamame", zh: "毛豆", ja: "枝豆" }, note: { en: "Boiled with Japanese sun-dried sea salt", zh: "用日本天日盐水煮", ja: "日本の天日塩で茹で上げ" } },
      { id: "seaweed-salad", name: { en: "Seaweed Salad", zh: "海藻沙拉", ja: "海藻サラダ" } },
      { id: "tofu-salad", name: { en: "Tofu Salad", zh: "豆腐沙拉", ja: "豆腐サラダ" }, note: { en: "Organic spring mix with Ninja sauce & Shiso", zh: "有机混合生菜配忍者酱与紫苏", ja: "オーガニックミックスリーフに忍者ソースと大葉" } },
      { id: "crab-salad", name: { en: "Crab Salad", zh: "蟹肉沙拉", ja: "カニサラダ" }, note: { en: "Organic spring mix, cucumber, crab & Yuzu miso dressing", zh: "有机混合生菜、黄瓜、蟹肉配柚子味噌酱", ja: "オーガニックミックスリーフ・胡瓜・カニ、柚子味噌ドレッシング" } },
      { id: "kaisen-salad", name: { en: "Kaisen Salad", zh: "海鲜沙拉", ja: "海鮮サラダ" }, note: { en: "Spring mix, salmon, maguro & crab with Ninja sauce", zh: "混合生菜、三文鱼、金枪鱼与蟹肉配忍者酱", ja: "ミックスリーフ・サーモン・マグロ・カニ、忍者ソース" }, price: "$22", priceNum: 22 },
      { id: "tako-yaki", name: { en: "Tako Yaki", zh: "章鱼烧", ja: "たこ焼き" }, note: { en: "6 pcs — cooked octopus balls with BBQ sauce & Karashi Mayo", zh: "6 件——章鱼小丸子配烧烤酱与芥末蛋黄酱", ja: "6個 — BBQソースとからしマヨ" } },
      { id: "tako-wasabi", name: { en: "Tako Wasabi", zh: "芥末章鱼", ja: "たこわさび" }, note: { en: "Cooked octopus with wasabi & seaweed", zh: "熟章鱼配芥末与海藻", ja: "茹で蛸のわさび海藻和え" }, price: "$6.50", priceNum: 6.5 },
      { id: "vegetable-tempura", name: { en: "Vegetable Tempura", zh: "蔬菜天妇罗", ja: "野菜天ぷら" }, note: { en: "4 pcs — shredded onion, kale & carrot patty", zh: "4 件——洋葱丝、羽衣甘蓝与胡萝卜炸饼", ja: "4個 — 玉ねぎ・ケール・人参のかき揚げ風" }, price: "$7", priceNum: 7 },
      { id: "shrimp-tempura", name: { en: "Shrimp Tempura", zh: "炸虾天妇罗", ja: "海老天ぷら" }, note: { en: "2 pcs", zh: "2 只", ja: "2本" } },
      { id: "salmon-carpaccio", name: { en: "Salmon Carpaccio", zh: "三文鱼薄切", ja: "サーモンカルパッチョ" }, note: { en: "Salmon sashimi, seaweed salad, ikura & baby leafs", zh: "三文鱼刺身、海藻沙拉、三文鱼籽与嫩叶菜", ja: "サーモン刺身・海藻サラダ・いくら・ベビーリーフ" }, price: "$18", priceNum: 18 },
      { id: "albacore-tuna-tataki", name: { en: "Albacore Tuna Tataki", zh: "炙烧长鳍金枪鱼", ja: "びんちょうマグロのたたき" }, note: { en: "Seared with Japanese herbs & house vinaigrette", zh: "轻炙后配日式香草与自制油醋汁", ja: "日本のハーブと自家製ビネグレットで炙り仕上げ" } },
      { id: "braised-mackerel-with-sweet-miso", name: { en: "Braised Mackerel with Sweet Miso", zh: "甜味噌炖鲭鱼", ja: "鯖の味噌煮" }, note: { en: "Wild caught, Koji-miso braised. Served with rice", zh: "野生鲭鱼以米曲味噌炖煮，配米饭", ja: "天然鯖を麹味噌で煮付け、ご飯付き" }, price: "$15", priceNum: 15 },
      { id: "onsen-tamago", name: { en: "Onsen Tamago", zh: "温泉蛋", ja: "温泉卵" }, note: { en: "Soft egg", zh: "溏心蛋", ja: "半熟卵" }, price: "$3", priceNum: 3 },
    ],
  },
  {
    title: { en: "Sashimi", zh: "刺身", ja: "刺身" },
    rows: [
      { id: "salmon-sashimi", name: { en: "Salmon Sashimi", zh: "三文鱼刺身", ja: "サーモン刺身" }, note: { en: "7 pcs", zh: "7 片", ja: "7切れ" }, price: "$17", priceNum: 17 },
      { id: "salmon-tuna", name: { en: "Salmon & Tuna", zh: "三文鱼金枪鱼双拼", ja: "サーモン＆マグロ" }, note: { en: "4 pcs salmon, 3 pcs tuna", zh: "三文鱼 4 片、金枪鱼 3 片", ja: "サーモン4切れ・マグロ3切れ" } },
      { id: "yellowfin-tuna-sashimi", name: { en: "Yellowfin Tuna Sashimi", zh: "黄鳍金枪鱼刺身", ja: "黄肌マグロ刺身" }, note: { en: "7 pcs", zh: "7 片", ja: "7切れ" } },
      { id: "sashimi-moriawase", name: { en: "Sashimi Moriawase", zh: "刺身拼盘", ja: "刺身盛り合わせ" }, note: { en: "Salmon, tuna & daily fresh cuts", zh: "三文鱼、金枪鱼与每日新鲜鱼获", ja: "サーモン・マグロ・本日の鮮魚" }, price: "$37", priceNum: 37 },
    ],
  },
  {
    title: { en: "Sushi Bowls", zh: "寿司丼", ja: "寿司ボウル" },
    rows: [
      { id: "salmon-bowl", name: { en: "Salmon Bowl", zh: "三文鱼丼", ja: "サーモンボウル" }, price: "$16", priceNum: 16 },
      { id: "tuna-bowl", name: { en: "Tuna Bowl", zh: "金枪鱼丼", ja: "マグロボウル" } },
      { id: "ninja-bomb-bowl", name: { en: "Ninja Bomb Bowl", zh: "忍者爆弹丼", ja: "ニンジャボムボウル" }, note: { en: "Salmon & shrimp tempura", zh: "三文鱼与炸虾天妇罗", ja: "サーモンと海老天" } },
      { id: "ninja-cali-bowl", name: { en: "Ninja Cali Bowl", zh: "忍者加州丼", ja: "ニンジャカリボウル" }, note: { en: "Crab salad & tuna", zh: "蟹肉沙拉与金枪鱼", ja: "カニサラダとマグロ" } },
      { id: "ninja-star-bowl", name: { en: "Ninja Star Bowl", zh: "忍者之星丼", ja: "ニンジャスターボウル" }, note: { en: "Smoked salmon, cream cheese & shrimp tempura", zh: "烟熏三文鱼、奶油奶酪与炸虾天妇罗", ja: "スモークサーモン・クリームチーズ・海老天" } },
      { id: "unagi-bowl", name: { en: "Unagi Bowl", zh: "鳗鱼丼", ja: "うなぎボウル" }, note: { en: "BBQ eel", zh: "烤鳗鱼", ja: "うなぎの蒲焼" } },
      { id: "smoked-salmon-cream-cheese-bowl", name: { en: "Smoked Salmon & Cream Cheese Bowl", zh: "烟熏三文鱼奶油奶酪丼", ja: "スモークサーモン＆クリームチーズボウル" } },
      { id: "crab-salad-bowl", name: { en: "Crab Salad Bowl", zh: "蟹肉沙拉丼", ja: "カニサラダボウル" } },
      { id: "shrimp-tempura-bowl", name: { en: "Shrimp Tempura Bowl", zh: "炸虾天妇罗丼", ja: "海老天ボウル" } },
      { id: "vegetable-tempura-bowl", name: { en: "Vegetable Tempura Bowl", zh: "蔬菜天妇罗丼", ja: "野菜天ボウル" } },
      { id: "green-ninja-bowl", name: { en: "Green Ninja Bowl", zh: "绿色忍者丼", ja: "グリーンニンジャボウル" }, note: { en: "Tofu & seaweed salad", zh: "豆腐与海藻沙拉", ja: "豆腐と海藻サラダ" } },
      { id: "chicken-karaage-bowl", name: { en: "Chicken Karaage Bowl", zh: "唐扬鸡块丼", ja: "鶏の唐揚げボウル" } },
    ],
  },
  {
    title: { en: "Specialty Bowls", zh: "招牌丼", ja: "スペシャルボウル" },
    rows: [
      { id: "tempura-donburi", name: { en: "Tempura Donburi", zh: "天妇罗盖饭", ja: "天丼" }, note: { en: "3 pc shrimp tempura, 3 pc veggie tempura on rice", zh: "3 只炸虾天妇罗、3 件蔬菜天妇罗盖在米饭上", ja: "海老天3本・野菜天3個をご飯に" }, price: "$20", priceNum: 20 },
      { id: "salmon-maguro-ikura-don", name: { en: "Salmon, Maguro & Ikura Don", zh: "三文鱼金枪鱼籽丼", ja: "サーモン・マグロ・いくら丼" }, price: "$26", priceNum: 26 },
      { id: "gyudon", name: { en: "Gyudon", zh: "牛肉盖饭", ja: "牛丼" }, note: { en: "Authentic sliced beef with onion & pickled ginger", zh: "正宗牛肉片配洋葱与腌姜", ja: "本格牛肉スライスに玉ねぎと紅生姜" }, price: "$19", priceNum: 19 },
      { id: "kaisen-don", name: { en: "Kaisen Don", zh: "海鲜丼", ja: "海鮮丼" }, note: { en: "Salmon, yellowfin tuna, bluefin tuna, scallop & daily special", zh: "三文鱼、黄鳍金枪鱼、蓝鳍金枪鱼、扇贝与每日特选", ja: "サーモン・黄肌マグロ・本マグロ・帆立・本日のおすすめ" }, price: "$32", priceNum: 32 },
      { id: "salmon-lover-don", name: { en: "Salmon Lover Don", zh: "三文鱼爱好者丼", ja: "サーモンラバー丼" }, note: { en: "Salmon sashimi & Ikura on sushi rice", zh: "三文鱼刺身与三文鱼籽盖在寿司饭上", ja: "サーモン刺身といくらを酢飯に" } },
      { id: "bluefin-tuna-don", name: { en: "Bluefin Tuna Don", zh: "蓝鳍金枪鱼丼", ja: "本マグロ丼" }, note: { en: "6 pcs Akami sashimi & Negitoro on rice", zh: "6 片赤身刺身与葱拌金枪鱼蓉盖在米饭上", ja: "赤身刺身6切れとねぎとろをご飯に" } },
      { id: "negitoro-don", name: { en: "Negitoro Don", zh: "葱拌金枪鱼蓉丼", ja: "ねぎとろ丼" }, note: { en: "Nakaochi mixed with Japanese green onion", zh: "中落鱼肉拌日本葱", ja: "中落ちを日本のねぎと和えて" } },
      { id: "chashu-don", name: { en: "Chashu Don", zh: "叉烧丼", ja: "チャーシュー丼" }, note: { en: "House braised pork belly on rice", zh: "自家卤制五花肉盖在米饭上", ja: "自家製煮豚をご飯に" } },
    ],
  },
  {
    title: { en: "Ramen & Noodles", zh: "拉面与面食", ja: "ラーメン＆麺" },
    rows: [
      { id: "ramen-1-pc-chashu", name: { en: "Ramen (1 pc Chashu)", zh: "拉面（1 片叉烧）", ja: "ラーメン（チャーシュー1枚）" }, note: { en: "Choose: Tonkotsu, Miso, Spicy Miso or Black Shoyu", zh: "可选：豚骨、味噌、香辣味噌或黑酱油", ja: "選択：とんこつ・味噌・辛味噌・黒醤油" } },
      { id: "ramen-4-pc-chashu", name: { en: "Ramen (4 pc Chashu)", zh: "拉面（4 片叉烧）", ja: "ラーメン（チャーシュー4枚）" }, note: { en: "Choose: Tonkotsu, Miso, Spicy Miso or Black Shoyu", zh: "可选：豚骨、味噌、香辣味噌或黑酱油", ja: "選択：とんこつ・味噌・辛味噌・黒醤油" } },
      { id: "veggie-ramen", name: { en: "Veggie Ramen", zh: "素菜拉面", ja: "ベジラーメン" }, note: { en: "Choose: Black Shoyu, Miso or Spicy Miso", zh: "可选：黑酱油、味噌或香辣味噌", ja: "選択：黒醤油・味噌・辛味噌" } },
      { id: "classic-yakisoba", name: { en: "Classic Yakisoba", zh: "经典日式炒面", ja: "昔ながらの焼きそば" }, note: { en: "Noodle with Japanese BBQ sauce & chicken (no broth)", zh: "日式烧烤酱炒面配鸡肉（无汤）", ja: "日本のBBQソースと鶏肉（スープなし）" } },
    ],
  },
  {
    title: { en: "Udon", zh: "乌冬面", ja: "うどん" },
    rows: [
      { id: "basic-udon", name: { en: "Basic Udon", zh: "基础乌冬", ja: "基本うどん" }, note: { en: "Marinated tofu protein", zh: "腌制豆腐", ja: "味付け豆腐" }, price: "$13", priceNum: 13 },
      { id: "shrimp-tempura-udon", name: { en: "Shrimp Tempura Udon", zh: "炸虾天妇罗乌冬", ja: "海老天うどん" } },
      { id: "vegetable-tempura-udon", name: { en: "Vegetable Tempura Udon", zh: "蔬菜天妇罗乌冬", ja: "野菜天うどん" } },
      { id: "beef-udon", name: { en: "Beef Udon", zh: "牛肉乌冬", ja: "牛肉うどん" }, note: { en: "Thin sliced beef with onion", zh: "薄切牛肉配洋葱", ja: "薄切り牛肉と玉ねぎ" } },
      { id: "chicken-curry-udon", name: { en: "Chicken Curry Udon", zh: "鸡肉咖喱乌冬", ja: "チキンカレーうどん" }, note: { en: "Authentic Japanese curry on udon", zh: "正宗日式咖喱乌冬", ja: "本格和風カレーのうどん" } },
      { id: "uni-carbonara-udon", name: { en: "Uni Carbonara Udon", zh: "海胆卡邦尼乌冬", ja: "うにカルボナーラうどん" }, note: { en: "Hokkaido Uni, Ikura, soft egg & Shiso", zh: "北海道海胆、三文鱼籽、溏心蛋与紫苏", ja: "北海道うに・いくら・半熟卵・大葉" } },
    ],
  },
  {
    title: { en: "Shinobi Rolls", zh: "忍卷 (8 件)", ja: "忍ロール (8貫)" },
    rows: [
      { id: "cucumber-shiso", name: { en: "Cucumber & Shiso", zh: "黄瓜紫苏卷", ja: "胡瓜と大葉" }, note: { en: "8 pcs", zh: "8 件", ja: "8貫" }, price: "$11", priceNum: 11 },
      { id: "marinated-tofu-cucumber-avocado", name: { en: "Marinated Tofu, Cucumber & Avocado", zh: "腌豆腐黄瓜牛油果卷", ja: "味付け豆腐・胡瓜・アボカド" }, note: { en: "8 pcs", zh: "8 件", ja: "8貫" }, price: "$12", priceNum: 12 },
      { id: "avocado-salmon", name: { en: "Avocado Salmon", zh: "牛油果三文鱼卷", ja: "アボカドサーモン" }, note: { en: "8 pcs", zh: "8 件", ja: "8貫" }, price: "$12.50", priceNum: 12.5 },
      { id: "veggie-tempura-avocado", name: { en: "Veggie Tempura & Avocado", zh: "蔬菜天妇罗牛油果卷", ja: "野菜天とアボカド" }, note: { en: "8 pcs", zh: "8 件", ja: "8貫" } },
      { id: "maguro-shiso", name: { en: "Maguro & Shiso", zh: "金枪鱼紫苏卷", ja: "マグロと大葉" }, note: { en: "8 pcs", zh: "8 件", ja: "8貫" } },
      { id: "chicken-karaage-roll", name: { en: "Chicken Karaage Roll", zh: "唐扬鸡块卷", ja: "鶏唐揚げロール" }, note: { en: "8 pcs", zh: "8 件", ja: "8貫" } },
      { id: "dynamite-roll", name: { en: "Dynamite Roll", zh: "炸弹卷", ja: "ダイナマイトロール" }, note: { en: "Shrimp tempura, avocado, cucumber", zh: "炸虾天妇罗、牛油果、黄瓜", ja: "海老天・アボカド・胡瓜" } },
      { id: "california-roll", name: { en: "California Roll", zh: "加州卷", ja: "カリフォルニアロール" }, note: { en: "Crab salad, avocado, cucumber, tobiko", zh: "蟹肉沙拉、牛油果、黄瓜、飞鱼籽", ja: "カニサラダ・アボカド・胡瓜・とびこ" } },
      { id: "rainbow-roll", name: { en: "Rainbow Roll", zh: "彩虹卷", ja: "レインボーロール" }, note: { en: "Cucumber, shrimp tempura, crab topped with salmon & maguro sashimi", zh: "黄瓜、炸虾天妇罗、蟹肉，上面铺三文鱼与金枪鱼刺身", ja: "胡瓜・海老天・カニの上にサーモンとマグロの刺身" } },
      { id: "bluefin-tuna-toro-taku-roll", name: { en: "Bluefin Tuna Toro Taku Roll", zh: "蓝鳍金枪鱼大腹腌萝卜卷", ja: "本マグロとろたくロール" }, note: { en: "Toro & Akami with Takuan, green onion, Shiso, cucumber", zh: "大腹与赤身配腌萝卜、葱、紫苏、黄瓜", ja: "トロと赤身に沢庵・ねぎ・大葉・胡瓜" } },
      { id: "negitoro-roll", name: { en: "Negitoro Roll", zh: "葱拌金枪鱼蓉卷", ja: "ねぎとろロール" }, note: { en: "Bluefin Tuna Toro & Akami, 8 pcs", zh: "蓝鳍金枪鱼大腹与赤身，8 件", ja: "本マグロのトロと赤身、8貫" } },
    ],
  },
  {
    title: { en: "Premium Rolls", zh: "特选卷 (8 件)", ja: "プレミアムロール (8貫)" },
    rows: [
      { id: "ninja-bomb-roll", name: { en: "Ninja Bomb Roll", zh: "忍者爆弹卷", ja: "ニンジャボムロール" }, note: { en: "Cucumber, avocado, shrimp tempura topped with salmon sashimi", zh: "黄瓜、牛油果、炸虾天妇罗，上面铺三文鱼刺身", ja: "胡瓜・アボカド・海老天の上にサーモン刺身" } },
      { id: "ninja-cali-roll", name: { en: "Ninja Cali Roll", zh: "忍者加州卷", ja: "ニンジャカリロール" }, note: { en: "Cucumber, maguro, crab topped with maguro sashimi", zh: "黄瓜、金枪鱼、蟹肉，上面铺金枪鱼刺身", ja: "胡瓜・マグロ・カニの上にマグロ刺身" } },
      { id: "ninja-star-roll", name: { en: "Ninja Star Roll", zh: "忍者之星卷", ja: "ニンジャスターロール" }, note: { en: "Cucumber, cream cheese, shrimp tempura topped with smoked salmon", zh: "黄瓜、奶油奶酪、炸虾天妇罗，上面铺烟熏三文鱼", ja: "胡瓜・クリームチーズ・海老天の上にスモークサーモン" } },
      { id: "3-premium-rolls", name: { en: "3 Premium Rolls", zh: "三款特选卷组合", ja: "プレミアムロール3種盛り" }, note: { en: "One of each Ninja Bomb, Ninja Cali, Ninja Star", zh: "忍者爆弹、忍者加州、忍者之星各一份", ja: "ニンジャボム・ニンジャカリ・ニンジャスター各1" }, price: "$48", priceNum: 48 },
    ],
  },
  {
    title: { en: "Pressed Sushi", zh: "押寿司 (6 件)", ja: "押し寿司 (6貫)" },
    rows: [
      { id: "torched-salmon-oshizushi", name: { en: "Torched Salmon Oshizushi", zh: "炙烧三文鱼押寿司", ja: "炙りサーモン押し寿司" }, note: { en: "6 pcs", zh: "6 件", ja: "6貫" }, price: "$19.50", priceNum: 19.5 },
      { id: "torched-scallop-oshizushi", name: { en: "Torched Scallop Oshizushi", zh: "炙烧扇贝押寿司", ja: "炙り帆立押し寿司" }, note: { en: "6 pcs", zh: "6 件", ja: "6貫" } },
      { id: "ebi-with-yuzu-sauce-oshizushi", name: { en: "Ebi with Yuzu Sauce Oshizushi", zh: "柚子酱虾押寿司", ja: "海老の柚子ソース押し寿司" }, note: { en: "6 pcs", zh: "6 件", ja: "6貫" } },
      { id: "maguro-oshizushi", name: { en: "Maguro Oshizushi", zh: "金枪鱼押寿司", ja: "マグロ押し寿司" }, note: { en: "6 pcs", zh: "6 件", ja: "6貫" } },
      { id: "unagi-sansho-pepper-oshizushi", name: { en: "Unagi & Sansho Pepper Oshizushi", zh: "鳗鱼山椒押寿司", ja: "うなぎと山椒の押し寿司" }, note: { en: "6 pcs", zh: "6 件", ja: "6貫" } },
    ],
  },
  {
    title: { en: "Party Trays", zh: "聚会拼盘", ja: "パーティートレイ" },
    rows: [
      { id: "house-selected-shinobi-tray-24-pcs", name: { en: "House Selected Shinobi Tray", zh: "店长精选忍卷拼盘", ja: "おまかせ忍トレイ" }, note: { en: "24 pcs — Cucumber & Shiso, Salmon, Yuzu Crab", zh: "24 件——黄瓜紫苏、三文鱼、柚子蟹肉", ja: "24貫 — 胡瓜と大葉・サーモン・柚子カニ" }, price: "$30", priceNum: 30 },
      { id: "house-selected-shinobi-tray-48-pcs", name: { en: "House Selected Shinobi Tray", zh: "店长精选忍卷拼盘", ja: "おまかせ忍トレイ" }, note: { en: "48 pcs — Cucumber & Shiso, Salmon, Maguro, Shrimp, Yuzu Crab, Chicken", zh: "48 件——黄瓜紫苏、三文鱼、金枪鱼、虾、柚子蟹肉、鸡肉", ja: "48貫 — 胡瓜と大葉・サーモン・マグロ・海老・柚子カニ・チキン" }, price: "$60", priceNum: 60 },
      { id: "popular-tray-24-pcs", name: { en: "Popular Tray", zh: "人气拼盘", ja: "人気トレイ" }, note: { en: "24 pcs — Avocado Salmon, Dynamite, Maguro & Shiso", zh: "24 件——牛油果三文鱼、炸弹卷、金枪鱼紫苏", ja: "24貫 — アボカドサーモン・ダイナマイト・マグロと大葉" }, price: "$35", priceNum: 35 },
      { id: "popular-tray-48-pcs", name: { en: "Popular Tray", zh: "人气拼盘", ja: "人気トレイ" }, note: { en: "48 pcs — Avocado Salmon, Dynamite, Maguro & Shiso, California, Ninja Bomb, Chicken", zh: "48 件——牛油果三文鱼、炸弹卷、金枪鱼紫苏、加州卷、忍者爆弹、鸡肉", ja: "48貫 — アボカドサーモン・ダイナマイト・マグロと大葉・カリフォルニア・ニンジャボム・チキン" }, price: "$72", priceNum: 72 },
      { id: "veggie-24pcs-tray", name: { en: "Veggie 24pcs Tray", zh: "蔬菜拼盘（24 件）", ja: "ベジトレイ24貫" }, note: { en: "Cucumber & Shiso, Marinated Tofu, Veggie Tempura", zh: "黄瓜紫苏、腌豆腐、蔬菜天妇罗", ja: "胡瓜と大葉・味付け豆腐・野菜天" }, price: "$33", priceNum: 33 },
    ],
  },
  {
    title: { en: "Party Platters", zh: "大型拼盘", ja: "パーティープラッター" },
    rows: [
      { id: "aburi-sushi-platter", name: { en: "Aburi Sushi Platter", zh: "炙寿司大拼盘", ja: "炙り寿司プラッター" }, note: { en: "42 pcs — Wagyu beef sushi, torched salmon, Unagi, dynamite & more. 3h notice", zh: "42 件——和牛寿司、炙烧三文鱼、鳗鱼、炸弹卷等，需提前 3 小时预订", ja: "42貫 — 和牛寿司・炙りサーモン・うなぎ・ダイナマイトなど、3時間前までに要予約" }, price: "$100", priceNum: 100 },
      { id: "pressed-sushi-platter", name: { en: "Pressed Sushi Platter", zh: "押寿司大拼盘", ja: "押し寿司プラッター" }, note: { en: "48 pcs — 6 kinds: torched salmon, salmon, maguro, ebi, unagi, scallop", zh: "48 件——6 种：炙烧三文鱼、三文鱼、金枪鱼、虾、鳗鱼、扇贝", ja: "48貫 — 6種：炙りサーモン・サーモン・マグロ・海老・うなぎ・帆立" }, price: "$95", priceNum: 95 },
    ],
  },
];

function AddButton({ id, names, price, priceNum }: { id: string; names: Loc; price?: string; priceNum?: number }) {
  const { t, i18n } = useTranslation();
  const base = i18n.language.split("-")[0];
  const lang = (["en", "zh", "ja"].includes(base) ? base : "en") as Lang;
  const { addItem, setIsOpen } = useCart();
  const [flash, setFlash] = useState(false);

  const handleAdd = () => {
    addItem({
      id,
      name: names,
      price: price ?? "TBD",
      priceNum: priceNum ?? 0,
    });
    setFlash(true);
    setTimeout(() => setFlash(false), 800);
    setIsOpen(true);
  };

  return (
    <button
      onClick={handleAdd}
      className={`shrink-0 w-7 h-7 rounded-full flex items-center justify-center transition-all duration-200 ${
        flash
          ? "bg-green-500 text-white scale-110"
          : "bg-[#1A1A1A] text-white hover:bg-[#D42B2B] hover:scale-110"
      }`}
      aria-label={`${t("menu.add")} ${names[lang]}`}
    >
      {flash ? <Check size={13} strokeWidth={3} /> : <Plus size={13} strokeWidth={3} />}
    </button>
  );
}

const sectionVariants = {
  hidden: { opacity: 0, y: 30 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.6 } },
};

export function MenuSection() {
  const { t, i18n } = useTranslation();
  const base = i18n.language.split("-")[0];
  const lang = (["en", "zh", "ja"].includes(base) ? base : "en") as Lang;

  return (
    <section id="menu" className="bg-[#FAF8F4] relative">
      <NorenDivider className="absolute top-0 left-0 -translate-y-full" />
      <div className="container mx-auto px-4 md:px-6 py-24">
        <div className="text-center max-w-2xl mx-auto mb-16">
          <h2 className="font-serif font-bold text-4xl md:text-5xl text-[#1A1A1A] mb-4">{t("menu.title")}</h2>
          <p className="text-[#1A1A1A]/70 text-lg">{t("menu.subtitle")}</p>
        </div>

        {/* Featured dishes */}
        <motion.div
          initial="hidden"
          animate="visible"
          variants={sectionVariants}
          className="grid grid-cols-1 md:grid-cols-3 gap-8 mb-20"
        >
          {FEATURED.map((item) => (
            <div
              key={item.name.en}
              className="bg-white rounded-xl overflow-hidden shadow-[0_4px_20px_rgba(0,0,0,0.06)] hover:shadow-[0_8px_30px_rgba(0,0,0,0.12)] transition-shadow duration-300 group flex flex-col"
            >
              <div className="relative aspect-[4/3] overflow-hidden bg-[#1A1A1A]/5">
                <img
                  src={item.image}
                  alt={item.name[lang]}
                  className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                />
                {item.tag && (
                  <span className="absolute top-3 left-3 bg-primary text-white text-xs font-bold px-3 py-1 rounded-full uppercase tracking-wide">
                    {t(`menu.tags.${item.tag}`)}
                  </span>
                )}
              </div>
              <div className="p-6 flex flex-col flex-1">
                <div className="flex justify-between items-start mb-3 gap-4">
                  <h3 className="font-serif font-bold text-xl text-[#1A1A1A] leading-tight">{item.name[lang]}</h3>
                  <span className="font-bold text-primary text-lg whitespace-nowrap">{item.price}</span>
                </div>
                <p className="text-[#1A1A1A]/70 text-sm leading-relaxed flex-1">{item.desc[lang]}</p>
                <div className="mt-4 flex justify-end">
                  <AddButton id={item.id} names={item.name} price={item.price} priceNum={item.priceNum} />
                </div>
              </div>
            </div>
          ))}
        </motion.div>

        {/* Full menu price list */}
        <div className="text-center mb-12">
          <h3 className="font-serif font-bold text-3xl text-[#1A1A1A] mb-3">{t("menu.fullMenuTitle")}</h3>
          <p className="text-[#1A1A1A]/60">{t("menu.fullMenuSubtitle")}</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-x-16 gap-y-12 max-w-5xl mx-auto">
          {SECTIONS.map((section) => (
            <div key={section.title.en}>
              <h4 className="font-serif font-bold text-xl text-primary mb-5 pb-2 border-b-2 border-primary/20">
                {section.title[lang]}
              </h4>
              <ul className="space-y-3">
                {section.rows.map((row, i) => (
                  <li key={`${row.name.en}-${i}`} className="flex items-center gap-2">
                    <div className="flex-1 min-w-0 flex items-baseline gap-2">
                      <span className="text-[#1A1A1A] font-medium text-sm shrink-0">{row.name[lang]}</span>
                      {row.note && (
                        <span className="text-[#1A1A1A]/45 font-normal text-xs truncate"> · {row.note[lang]}</span>
                      )}
                      <span className="flex-1 border-b border-dotted border-[#1A1A1A]/20 translate-y-[-3px] min-w-[8px]" />
                      {row.price ? (
                        <span className="font-bold text-[#1A1A1A] text-sm whitespace-nowrap shrink-0">{row.price}</span>
                      ) : (
                        <span className="font-normal text-[#1A1A1A]/40 text-xs whitespace-nowrap shrink-0">{t("menu.askPrice")}</span>
                      )}
                    </div>
                    <AddButton id={row.id} names={row.name} price={row.price} priceNum={row.priceNum} />
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        <p className="text-center text-[#1A1A1A]/40 text-sm mt-16 max-w-2xl mx-auto">
          {t("menu.disclaimer")}
        </p>
      </div>
    </section>
  );
}
