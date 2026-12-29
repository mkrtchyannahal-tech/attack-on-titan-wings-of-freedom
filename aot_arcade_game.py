import os
import json
import math
import wave
import struct
import random
import arcade

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
SCREEN_TITLE = "Attack on Titan: Wings of Freedom (Python Arcade)"

GRAVITY = 18.0
GROUND_Y = 110
WORLD_WIDTH = 3400
CEILING_Y = SCREEN_HEIGHT - 45

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVE_FILE = os.path.join(BASE_DIR, "save_data.json")
SOUND_DIR = os.path.join(BASE_DIR, "aot_game_assets")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
CUTSCENE_DIR = os.path.join(ASSETS_DIR, "cutscene_assets")


def draw_rect_lrbt(left, right, bottom, top, color):
    if hasattr(arcade, "draw_lrbt_rectangle_filled"):
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, color)
    elif hasattr(arcade, "draw_lrtb_rectangle_filled"):
        arcade.draw_lrtb_rectangle_filled(left, right, top, bottom, color)


def draw_rect_filled(cx, cy, w, h, color):
    draw_rect_lrbt(cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2, color)


def draw_rect_outline(cx, cy, w, h, color, border_width=2):
    if hasattr(arcade, "draw_lrbt_rectangle_outline"):
        arcade.draw_lrbt_rectangle_outline(
            cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2, color, border_width
        )
    elif hasattr(arcade, "draw_rectangle_outline"):
        arcade.draw_rectangle_outline(cx, cy, w, h, color, border_width)


def draw_texture_compat(texture, cx, cy, w, h, angle=0, alpha=255):
    if texture is None:
        return
    try:
        if hasattr(arcade, "draw_texture_rect"):
            rect = arcade.XYWH(cx, cy, abs(w), abs(h))
            arcade.draw_texture_rect(texture, rect, angle=angle, alpha=alpha)
        else:
            arcade.draw_scaled_texture_rectangle(
                cx, cy, texture, scale=abs(w) / max(1, texture.width), angle=angle, alpha=alpha
            )
    except Exception:
        pass


def play_sound_compat(sound, volume=0.5, loop=False):
    if sound is None:
        return None
    try:
        return arcade.play_sound(sound, volume=volume, loop=loop)
    except TypeError:
        try:
            return arcade.play_sound(sound, volume=volume, looping=loop)
        except Exception:
            return None


def generate_wav_assets():
    os.makedirs(SOUND_DIR, exist_ok=True)
    sample_rate = 22050

    def write_wav(filename, samples):
        path = os.path.join(SOUND_DIR, filename)
        if os.path.exists(path):
            return path
        with wave.open(path, "w") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            raw = bytearray()
            for s in samples:
                val = max(-32767, min(32767, int(s * 32767)))
                raw.extend(struct.pack("<h", val))
            wf.writeframes(raw)
        return path

    odm_samples = []
    for i in range(int(sample_rate * 0.28)):
        t = i / sample_rate
        freq = 900 + 1800 * t
        noise = random.uniform(-0.25, 0.25)
        env = math.sin(math.pi * (t / 0.28))
        odm_samples.append((0.45 * math.sin(2 * math.pi * freq * t) + noise) * env)
    write_wav("odm.wav", odm_samples)

    slash_samples = []
    for i in range(int(sample_rate * 0.22)):
        t = i / sample_rate
        freq = 2400 * math.exp(-t * 14) + 320
        env = math.exp(-t * 12)
        slash_samples.append((0.6 * math.sin(2 * math.pi * freq * t) + random.uniform(-0.35, 0.35)) * env)
    write_wav("slash.wav", slash_samples)

    roar_samples = []
    for i in range(int(sample_rate * 0.65)):
        t = i / sample_rate
        freq = 115 - 45 * t + 12 * math.sin(2 * math.pi * 22 * t)
        env = math.sin(math.pi * min(1.0, t / 0.65))
        roar_samples.append((0.65 * math.sin(2 * math.pi * freq * t) + random.uniform(-0.3, 0.3)) * env)
    write_wav("roar.wav", roar_samples)

    pickup_samples = []
    for i in range(int(sample_rate * 0.20)):
        t = i / sample_rate
        freq = 520 if t < 0.09 else 780
        env = 1.0 - (t / 0.20)
        pickup_samples.append(0.45 * math.sin(2 * math.pi * freq * t) * env)
    write_wav("pickup.wav", pickup_samples)

    drink_samples = []
    for i in range(int(sample_rate * 0.35)):
        t = i / sample_rate
        gulp = math.sin(2 * math.pi * 7.5 * t)
        freq = 300 + 180 * gulp
        env = math.sin(math.pi * (t / 0.35))
        drink_samples.append(0.45 * math.sin(2 * math.pi * freq * t) * max(0, gulp) * env)
    write_wav("drink.wav", drink_samples)

    bgm_samples = []
    notes = [146.83, 146.83, 174.61, 220.00, 196.00, 174.61, 164.81, 146.83,
             130.81, 130.81, 146.83, 174.61, 164.81, 146.83, 130.81, 146.83]
    beat_dur = 0.375
    total_dur = len(notes) * beat_dur
    for i in range(int(sample_rate * total_dur)):
        t = i / sample_rate
        idx = min(len(notes) - 1, int(t / beat_dur))
        local_t = t - idx * beat_dur
        f = notes[idx]
        env = math.exp(-local_t * 3.5)
        bass = 0.22 * math.sin(2 * math.pi * (f * 0.5) * t)
        lead = 0.18 * math.sin(2 * math.pi * f * t) * env
        bgm_samples.append(bass + lead)
    write_wav("bgm.wav", bgm_samples)


CHARACTERS = {
    "eren": {
        "id": "eren",
        "name": "Эрен Йегер",
        "title": "Носитель Атакующего титана",
        "desc": "Шкала ярости: при 100% нажми [T], чтобы обратиться в 15-метрового Атакующего титана!",
        "hp": 115,
        "gas": 110,
        "speed_mult": 1.05,
        "dmg_mult": 1.15,
        "gas_save": 1.0,
        "can_shift": True,
        "whirlwind": False,
        "cape_color": (38, 105, 58),
    },
    "levi": {
        "id": "levi",
        "name": "Леви Аккерман",
        "title": "Сильнейший воин человечества",
        "desc": "Сила Аккермана: скорость УПМ x2.0, урон x1.8, расход газа -40%, вихревой удар на [R]!",
        "hp": 130,
        "gas": 130,
        "speed_mult": 1.85,
        "dmg_mult": 1.80,
        "gas_save": 0.60,
        "can_shift": False,
        "whirlwind": True,
        "cape_color": (34, 98, 54),
    },
    "mikasa": {
        "id": "mikasa",
        "name": "Микаса Аккерман",
        "title": "Гений Разведкорпуса (Аккерман)",
        "desc": "Сила Аккермана: 150 HP, урон клинками x2.0, скорость x1.55 и красный шарф защиты!",
        "hp": 150,
        "gas": 125,
        "speed_mult": 1.55,
        "dmg_mult": 2.00,
        "gas_save": 0.72,
        "can_shift": False,
        "whirlwind": False,
        "cape_color": (165, 34, 42),
    },
    "armin": {
        "id": "armin",
        "name": "Армин Арлерт",
        "title": "Тактик Разведкорпуса",
        "desc": "Тактика: баллоны газа 170 ед., фляга [F] восстанавливает x2 сил и HP, быстрая перезарядка.",
        "hp": 105,
        "gas": 170,
        "speed_mult": 1.15,
        "dmg_mult": 1.05,
        "gas_save": 0.68,
        "can_shift": False,
        "whirlwind": False,
        "cape_color": (38, 105, 58),
    },
}

CHAPTERS = [
    {
        "id": 1,
        "title": "Глава 1: Оборона округа Трост",
        "bg": "trost",
        "subtitle": "Прорыв ворот. Зачистите улицы от чистых и аномальных титанов.",
        "dialogue": [
            ("Пиксис", "Бойцы! Титаны ворвались в Трост. Не дайте им пройти к внутренней стене Роза!"),
            ("Эрен", "Я перебью их всех до единого! Проверяйте газ в баллонах и запасные клинки."),
            ("Микаса", "Эрен, не лезь напролом один. Используй тросы УПМ (ЛКМ) и бей в затылок (E / ПКМ)!"),
        ],
        "enemies": [
            {"type": "pure_runner", "x": 950},
            {"type": "pure_crawler", "x": 1450},
            {"type": "pure_jumper", "x": 1950},
            {"type": "pure_big", "x": 2550},
        ],
    },
    {
        "id": 2,
        "title": "Глава 2: Лес гигантских деревьев",
        "bg": "forest",
        "subtitle": "57-я вылазка за стены. Засада Женской особи и лесных аномалов.",
        "dialogue": [
            ("Эрвин", "Мы вошли в Лес гигантских деревьев. Держите высоту на тросах УПМ!"),
            ("Леви", "Следите за клинками и не забывайте пить воду из фляги [F], если выдохлись."),
            ("Армин", "Осторожно! Впереди аномальные титаны и Женская особь с кристаллизацией!"),
        ],
        "enemies": [
            {"type": "pure_jumper", "x": 900},
            {"type": "pure_runner", "x": 1400},
            {"type": "pure_big", "x": 1900},
            {"type": "female_titan", "x": 2700},
        ],
    },
    {
        "id": 3,
        "title": "Глава 3: Ночная осада замка Утгард",
        "bg": "utgard",
        "subtitle": "Ночной штурм руин башни. Орда чистых титанов и Звероподобный.",
        "dialogue": [
            ("Армин", "Ночь, но эти титаны продолжают двигаться! Нам нужно продержаться до рассвета!"),
            ("Микаса", "Держитесь ближе к башням. Я прикрою фланги."),
            ("Леви", "Настал мой черёд. Использую вихревой удар [R], чтобы порубить их в капусту."),
        ],
        "enemies": [
            {"type": "pure_crawler", "x": 850},
            {"type": "pure_runner", "x": 1300},
            {"type": "pure_jumper", "x": 1750},
            {"type": "pure_big", "x": 2200},
            {"type": "beast_titan", "x": 2850},
        ],
    },
    {
        "id": 4,
        "title": "Глава 4: Снежная крепость в горах",
        "bg": "snow",
        "subtitle": "Тяжёлый марш в метель. Столкновение с Бронированным титаном.",
        "dialogue": [
            ("Эрвин", "Вьюга скрывает обзор, но наш путь лежит через горный перевал!"),
            ("Эрен", "Райнер... Бронированный титан здесь! Моя ярость на пределе [T]!"),
            ("Леви", "Бейте по суставам и затылку, когда он открывается после тарана!"),
        ],
        "enemies": [
            {"type": "pure_big", "x": 950},
            {"type": "pure_crawler", "x": 1500},
            {"type": "pure_jumper", "x": 2050},
            {"type": "armored_titan", "x": 2750},
        ],
    },
    {
        "id": 5,
        "title": "Глава 5: Финал в Шиганшине — Колоссальный",
        "bg": "colossal",
        "subtitle": "Решающая битва у стены Мария против 60-метрового Колоссального титана.",
        "dialogue": [
            ("Эрвин", "Отдайте свои сердца! Это последний бой за возвращение стены Мария!"),
            ("Армин", "Остерегайтесь выброса обжигающего пара Колоссального титана — отлетайте на тросах!"),
            ("Эрен", "Вперёд! Сегодня мы поставим точку в этой войне!"),
        ],
        "enemies": [
            {"type": "pure_runner", "x": 900},
            {"type": "pure_big", "x": 1450},
            {"type": "armored_titan", "x": 2050},
            {"type": "colossal_titan", "x": 2850},
        ],
    },
]


def find_assets_root():
    candidates = [
        ASSETS_DIR,
        os.path.join(ASSETS_DIR, "assets"),
        os.path.join(os.getcwd(), "assets"),
        os.path.join(os.getcwd(), "assets", "assets"),
    ]
    for c in candidates:
        if os.path.isdir(os.path.join(c, "sheet1_survey_and_titans")) or os.path.isdir(os.path.join(c, "sheet3_shifters_and_props")):
            return c
    return ASSETS_DIR


class SpriteBank:
    def __init__(self):
        self.root = find_assets_root()
        self.cutscene_root = os.path.join(self.root, "cutscene_assets")
        self.cutscene_bgs = {}
        self.cutscene_portraits = {}
        self.char_states = {}
        self.titan_states = {}
        self.attack_titan_states = {}
        self.prop_textures = {}
        self.loaded_count = 0
        self._load_all()
        print(f"[SpriteBank] Папка ассетов: {self.root} | Успешно загружено текстур: {self.loaded_count}")

    def _safe_load(self, path):
        actual_path = path
        if not os.path.exists(actual_path):
            alt = path[:-4] + ".PNG" if path.lower().endswith(".png") else path
            if os.path.exists(alt):
                actual_path = alt
            else:
                return None
        try:
            tex = arcade.load_texture(actual_path)
            if tex is not None and getattr(tex, "width", 0) > 0:
                self.loaded_count += 1
                return tex
        except Exception as e:
            print(f"[SpriteBank] Ошибка загрузки {actual_path}: {e}")
        return None

    def _flip_tex(self, tex):
        if tex is None:
            return None
        try:
            if hasattr(tex, "flip_left_right"):
                flipped = tex.flip_left_right()
                if flipped is not None:
                    return flipped
            elif hasattr(tex, "flip_horizontally"):
                flipped = tex.flip_horizontally()
                if flipped is not None:
                    return flipped
        except Exception:
            pass
        return tex

    def _make_state_frames(self, paths):
        right_list = []
        left_list = []
        for p in paths:
            tex = self._safe_load(p)
            if tex is not None:
                right_list.append(tex)
                left_list.append(self._flip_tex(tex))
        return {"right": right_list, "left": left_list} if right_list else None

    def _load_all(self):
        bg_map = {
            "trost": "trost.png",
            "forest": "forest.png",
            "utgard": "utgard.png",
            "snow": "snow.png",
            "colossal": "Shiganshina_fall.png",
            "shiganshina": "Shiganshina_fall.png",
        }
        for key, fname in bg_map.items():
            tex = self._safe_load(os.path.join(self.cutscene_root, "backgrounds", fname))
            if tex is not None:
                self.cutscene_bgs[key] = tex

        char_keys = ["armin", "eren", "erwin", "levi", "mikasa", "pixis"]
        for ck in char_keys:
            closed_tex = self._safe_load(os.path.join(self.cutscene_root, "portraits", f"{ck}_closed.png"))
            open_tex = self._safe_load(os.path.join(self.cutscene_root, "portraits", f"{ck}_open.png"))
            if closed_tex or open_tex:
                self.cutscene_portraits[ck] = {
                    "closed": closed_tex or open_tex,
                    "open": open_tex or closed_tex,
                }

        s1 = os.path.join(self.root, "sheet1_survey_and_titans")
        s2 = os.path.join(self.root, "sheet2_titan_states")
        s3 = os.path.join(self.root, "sheet3_shifters_and_props")

        shared_aerial = [
            os.path.join(s1, "scout_soldier_aerial_attack.png"),
            os.path.join(s1, "scout_soldier_flying_attack.png"),
        ]
        shared_attack = [
            os.path.join(s1, "scout_soldier_dual_blades.png"),
            os.path.join(s1, "scout_soldier_sword_pose.png"),
        ]
        shared_hurt = [os.path.join(s3, "scout_soldier_injured.png")]

        char_state_paths = {
            "levi": {
                "idle": [os.path.join(s3, "levi_ackerman_standing.png")],
                "run": [
                    os.path.join(s3, "levi_ackerman_standing.png"),
                    os.path.join(s1, "scout_soldier_sword_pose.png"),
                ],
                "aerial": shared_aerial,
                "attack": shared_attack,
                "whirlwind": [os.path.join(s3, "levi_ackerman_blade_spin.png")],
                "hurt": shared_hurt,
            },
            "mikasa": {
                "idle": [os.path.join(s1, "scout_soldier_sword_pose.png")],
                "run": [
                    os.path.join(s3, "mikasa_ackerman_running.png"),
                    os.path.join(s1, "scout_soldier_dual_blades.png"),
                ],
                "aerial": shared_aerial,
                "attack": [
                    os.path.join(s1, "scout_soldier_dual_blades.png"),
                    os.path.join(s1, "scout_soldier_aerial_attack.png"),
                ],
                "hurt": shared_hurt,
            },
            "eren": {
                "idle": [os.path.join(s1, "scout_soldier_idle.png")],
                "run": [
                    os.path.join(s3, "eren_yeager_running.png"),
                    os.path.join(s1, "scout_soldier_sword_pose.png"),
                ],
                "aerial": shared_aerial,
                "attack": shared_attack,
                "hurt": shared_hurt,
            },
            "armin": {
                "idle": [os.path.join(s1, "scout_soldier_idle.png")],
                "run": [
                    os.path.join(s1, "scout_soldier_idle.png"),
                    os.path.join(s1, "scout_soldier_sword_pose.png"),
                ],
                "aerial": shared_aerial,
                "attack": shared_attack,
                "hurt": shared_hurt,
            },
        }
        for cid, st_dict in char_state_paths.items():
            self.char_states[cid] = {}
            for st_name, paths in st_dict.items():
                frames = self._make_state_frames(paths)
                if frames:
                    self.char_states[cid][st_name] = frames

        at_paths = {
            "idle": [
                os.path.join(s1, "attack_titan_standing.png"),
                os.path.join(s2, "attack_titan_fighting_stance.png"),
            ],
            "run": [
                os.path.join(s1, "attack_titan_running.png"),
                os.path.join(s2, "attack_titan_running.png"),
            ],
            "attack": [
                os.path.join(s1, "attack_titan_punch.png"),
                os.path.join(s2, "attack_titan_punch_running.png"),
            ],
        }
        for st_name, paths in at_paths.items():
            frames = self._make_state_frames(paths)
            if frames:
                self.attack_titan_states[st_name] = frames

        titan_state_paths = {
            "colossal_titan": {
                "idle": [os.path.join(s2, "colossal_titan_standing.png")],
                "walk": [
                    os.path.join(s2, "colossal_titan_standing.png"),
                    os.path.join(s2, "colossal_titan_crouching.png"),
                ],
                "attack": [
                    os.path.join(s2, "colossal_titan_punch.png"),
                    os.path.join(s2, "colossal_titan_roaring.png"),
                ],
            },
            "armored_titan": {
                "idle": [os.path.join(s2, "armored_titan_fighting_stance.png")],
                "walk": [
                    os.path.join(s1, "armored_titan_running.png"),
                    os.path.join(s2, "armored_titan_running.png"),
                ],
                "attack": [
                    os.path.join(s1, "armored_titan_punch.png"),
                    os.path.join(s2, "armored_titan_grabbing.png"),
                ],
            },
            "beast_titan": {
                "idle": [os.path.join(s3, "beast_titan_standing.png")],
                "walk": [
                    os.path.join(s3, "beast_titan_standing.png"),
                    os.path.join(s3, "beast_titan_crouching.png"),
                ],
                "attack": [
                    os.path.join(s3, "beast_titan_holding_rock.png"),
                    os.path.join(s3, "beast_titan_throwing_rock.png"),
                    os.path.join(s3, "beast_titan_roaring.png"),
                ],
            },
            "female_titan": {
                "idle": [os.path.join(s2, "female_titan_fighting_stance.png")],
                "walk": [os.path.join(s2, "female_titan_running.png")],
                "attack": [
                    os.path.join(s2, "female_titan_kick.png"),
                    os.path.join(s2, "female_titan_hardened_guard.png"),
                ],
            },
            "pure_big": {
                "idle": [os.path.join(s1, "pure_titan_standing.png")],
                "walk": [
                    os.path.join(s1, "pure_titan_standing.png"),
                    os.path.join(s1, "pure_titan_reaching.png"),
                ],
                "attack": [os.path.join(s2, "pure_titan_reaching.png")],
            },
            "pure_runner": {
                "idle": [os.path.join(s2, "pure_titan_standing.png")],
                "walk": [
                    os.path.join(s1, "pure_titan_running_small.png"),
                    os.path.join(s1, "pure_titan_running_angry.png"),
                    os.path.join(s2, "pure_titan_running.png"),
                ],
                "attack": [os.path.join(s1, "pure_titan_reaching.png")],
            },
            "pure_jumper": {
                "idle": [os.path.join(s1, "pure_titan_crouching.png")],
                "walk": [
                    os.path.join(s1, "pure_titan_crouching.png"),
                    os.path.join(s1, "pure_titan_running_angry.png"),
                ],
                "attack": [os.path.join(s2, "pure_titan_reaching.png")],
            },
            "pure_crawler": {
                "idle": [os.path.join(s1, "pure_titan_crawling.png")],
                "walk": [os.path.join(s1, "pure_titan_crawling.png")],
                "attack": [os.path.join(s1, "pure_titan_crawling.png")],
            },
        }
        for t_type, st_dict in titan_state_paths.items():
            self.titan_states[t_type] = {}
            for st_name, paths in st_dict.items():
                frames = self._make_state_frames(paths)
                if frames:
                    self.titan_states[t_type][st_name] = frames

        prop_map = {
            "gas": os.path.join(s3, "gas_canister.png"),
            "blades": os.path.join(s3, "thunder_spear.png"),
            "canteen": os.path.join(s3, "bread_loaf.png"),
            "emblem": os.path.join(s3, "survey_corps_emblem.png"),
        }
        for pname, ppath in prop_map.items():
            tex = self._safe_load(ppath)
            if tex is not None:
                self.prop_textures[pname] = tex

    def get_portrait_key(self, speaker_name):
        s = speaker_name.lower()
        if "эрен" in s or "eren" in s:
            return "eren"
        if "микаса" in s or "mikasa" in s:
            return "mikasa"
        if "леви" in s or "levi" in s:
            return "levi"
        if "эрвин" in s or "erwin" in s:
            return "erwin"
        if "армин" in s or "armin" in s:
            return "armin"
        if "пиксис" in s or "pixis" in s:
            return "pixis"
        return None


def load_progress():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return max(1, min(len(CHAPTERS), int(data.get("unlocked_chapter", 1))))
        except Exception:
            pass
    return 1


def save_progress(chapter_num):
    cur = load_progress()
    new_val = max(cur, min(len(CHAPTERS), chapter_num))
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump({"unlocked_chapter": new_val}, f)
    except Exception:
        pass


def draw_medkit_icon(cx, cy, scale=1.0):
    w, h = 28 * scale, 22 * scale
    draw_rect_filled(cx, cy, w, h, (215, 48, 48))
    draw_rect_filled(cx, cy + h * 0.25, w, h * 0.35, (240, 244, 248))
    draw_rect_outline(cx, cy, w, h, (40, 25, 25), 2)
    draw_rect_outline(cx, cy + h * 0.58, w * 0.42, h * 0.24, (90, 40, 35), 2)
    draw_rect_filled(cx, cy - h * 0.08, w * 0.36, h * 0.14, (46, 185, 85))
    draw_rect_filled(cx, cy - h * 0.08, w * 0.14, h * 0.42, (46, 185, 85))


def draw_silver_gas_icon(cx, cy, scale=1.0):
    w, h = 14 * scale, 36 * scale
    draw_rect_filled(cx, cy, w, h, (195, 205, 218))
    draw_rect_filled(cx - w * 0.22, cy, w * 0.25, h * 0.9, (235, 242, 250))
    draw_rect_filled(cx + w * 0.25, cy, w * 0.25, h * 0.9, (140, 152, 168))
    arcade.draw_circle_filled(cx, cy + h * 0.5, w * 0.5, (185, 196, 210))
    arcade.draw_circle_filled(cx, cy - h * 0.5, w * 0.5, (165, 176, 192))
    draw_rect_filled(cx, cy + h * 0.68, w * 0.35, h * 0.22, (160, 170, 185))
    draw_rect_outline(cx, cy, w, h, (55, 65, 78), 1.5)


def draw_single_edge_blade_icon(cx, cy, scale=1.0):
    w, h = 10 * scale, 36 * scale
    draw_rect_filled(cx, cy + 4 * scale, w * 0.65, h * 0.78, (215, 224, 235))
    draw_rect_filled(cx + w * 0.26, cy + 4 * scale, w * 0.18, h * 0.78, (248, 252, 255))
    for dy in (-6, 2, 10):
        arcade.draw_line(cx - w * 0.3, cy + dy * scale, cx + w * 0.3, (dy + 3) * scale + cy, (110, 122, 138), 1.5)
    draw_rect_filled(cx, cy - h * 0.42, w * 0.85, h * 0.22, (95, 105, 118))


def draw_canteen_icon(cx, cy, scale=1.0):
    r = 12 * scale
    arcade.draw_circle_filled(cx, cy - 2 * scale, r, (78, 112, 82))
    arcade.draw_circle_outline(cx, cy - 2 * scale, r, (35, 52, 38), 2)
    draw_rect_filled(cx, cy + r * 0.95, 7 * scale, 6 * scale, (155, 125, 85))
    arcade.draw_circle_filled(cx + 3 * scale, cy + 2 * scale, 4 * scale, (115, 190, 245))


def draw_wings_emblem(cx, cy, scale=1.0):
    for side in (-1, 1):
        for i in range(4):
            ox = cx + side * (8 + i * 5) * scale
            oy = cy + (10 - i * 5) * scale
            col = (240, 245, 252) if i % 2 == 0 else (45, 95, 175)
            draw_rect_filled(ox, oy, 14 * scale, 5 * scale, col)
    draw_rect_outline(cx, cy, 34 * scale, 42 * scale, (215, 185, 95), 2)


def draw_level_background(bg_type, cam_x, sprite_bank=None, is_cutscene=False):
    if is_cutscene and sprite_bank and bg_type in sprite_bank.cutscene_bgs:
        draw_texture_compat(
            sprite_bank.cutscene_bgs[bg_type],
            SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2,
            SCREEN_WIDTH, SCREEN_HEIGHT
        )
        return

    if bg_type == "trost":
        draw_rect_lrbt(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (132, 176, 218))
        draw_rect_lrbt(0, SCREEN_WIDTH, GROUND_Y, 390, (175, 164, 148))
        for i in range(18):
            wx = (i * 140 - int(cam_x * 0.2)) % (SCREEN_WIDTH + 140) - 70
            draw_rect_outline(wx, 250, 140, 280, (135, 124, 110), 2)
        for i in range(14):
            hx = (i * 230 - int(cam_x * 0.5)) % (SCREEN_WIDTH + 230) - 115
            draw_rect_lrbt(hx - 65, hx + 65, GROUND_Y, GROUND_Y + 135, (215, 202, 182))
            arcade.draw_triangle_filled(hx - 75, GROUND_Y + 135, hx + 75, GROUND_Y + 135, hx, GROUND_Y + 195, (168, 72, 54))
    elif bg_type == "forest":
        draw_rect_lrbt(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (38, 68, 48))
        for i in range(12):
            tx = (i * 260 - int(cam_x * 0.45)) % (SCREEN_WIDTH + 260) - 130
            draw_rect_lrbt(tx - 42, tx + 42, GROUND_Y, SCREEN_HEIGHT, (78, 56, 38))
            arcade.draw_circle_filled(tx, SCREEN_HEIGHT - 40, 130, (28, 88, 44))
    elif bg_type == "utgard":
        draw_rect_lrbt(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (22, 26, 48))
        arcade.draw_circle_filled(1040, 580, 44, (238, 240, 215))
        for i in range(8):
            bx = (i * 320 - int(cam_x * 0.35)) % (SCREEN_WIDTH + 320) - 160
            draw_rect_lrbt(bx - 55, bx + 55, GROUND_Y, 440, (68, 72, 88))
            draw_rect_outline(bx, 275, 110, 330, (42, 46, 60), 2)
    elif bg_type == "snow":
        draw_rect_lrbt(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (185, 205, 225))
        for i in range(7):
            mx = (i * 340 - int(cam_x * 0.25)) % (SCREEN_WIDTH + 340) - 170
            arcade.draw_triangle_filled(mx - 180, GROUND_Y, mx + 180, GROUND_Y, mx, 490, (225, 236, 248))
            arcade.draw_triangle_filled(mx - 90, 300, mx + 90, 300, mx, 490, (250, 253, 255))
    else:
        draw_rect_lrbt(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (95, 38, 28))
        draw_rect_lrbt(0, SCREEN_WIDTH, GROUND_Y, 370, (125, 85, 72))
        for i in range(12):
            rx = (i * 250 - int(cam_x * 0.5)) % (SCREEN_WIDTH + 250) - 125
            draw_rect_lrbt(rx - 55, rx + 55, GROUND_Y, GROUND_Y + 115, (85, 58, 52))
            arcade.draw_circle_filled(rx, GROUND_Y + 125, 24, (235, 115, 35))

    ground_col = (228, 236, 245) if bg_type == "snow" else (78, 74, 68)
    draw_rect_lrbt(0, SCREEN_WIDTH, 0, GROUND_Y, ground_col)
    draw_rect_lrbt(0, SCREEN_WIDTH, GROUND_Y - 6, GROUND_Y, (45, 42, 38))


def draw_vn_portrait(speaker, cx, cy, sprite_bank=None, is_talking=False, w=230, h=270):
    if sprite_bank:
        ck = sprite_bank.get_portrait_key(speaker)
        if ck and ck in sprite_bank.cutscene_portraits:
            state_key = "open" if is_talking else "closed"
            tex = sprite_bank.cutscene_portraits[ck][state_key]
            draw_texture_compat(tex, cx, cy, w, h)
            return

    draw_rect_filled(cx, cy, 210, 250, (32, 38, 48))
    draw_rect_outline(cx, cy, 210, 250, (215, 185, 95), 3)


class FloatingText:
    def __init__(self, x, y, text, color=(255, 235, 95)):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.timer = 0.75

    def update(self, dt):
        self.timer -= dt
        self.y += 45.0 * dt


class Player:
    def __init__(self, char_id, sprite_bank):
        self.char_id = char_id
        self.cfg = CHARACTERS[char_id]
        self.bank = sprite_bank
        self.x = 220.0
        self.y = float(GROUND_Y + 42)
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1

        self.max_hp = float(self.cfg["hp"])
        self.hp = self.max_hp
        self.max_gas = float(self.cfg["gas"])
        self.gas = self.max_gas
        self.stamina = 100.0
        self.rage = 0.0

        self.is_titan = False
        self.titan_timer = 0.0

        self.grapple_active = False
        self.grapple_x = 0.0
        self.grapple_y = 0.0

        self.attack_timer = 0.0
        self.whirlwind_timer = 0.0
        self.drink_timer = 0.0
        self.invuln_timer = 0.0
        self.anim_time = 0.0

        self.sprite = None
        self.current_tex = None
        states = self.bank.char_states.get(self.char_id, {})
        idle_frames = states.get("idle", {}).get("right", [])
        if idle_frames:
            self.sprite = arcade.Sprite(idle_frames[0])
            self.current_tex = idle_frames[0]

    def update(self, dt, keys):
        self.anim_time += dt
        if self.attack_timer > 0:
            self.attack_timer = max(0.0, self.attack_timer - dt)
        if self.whirlwind_timer > 0:
            self.whirlwind_timer = max(0.0, self.whirlwind_timer - dt)
        if self.drink_timer > 0:
            self.drink_timer = max(0.0, self.drink_timer - dt)
        if self.invuln_timer > 0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)

        if self.is_titan:
            self.titan_timer -= dt
            if self.titan_timer <= 0:
                self.is_titan = False
                self.y = max(self.y, GROUND_Y + 42)

        move_speed = 330.0 * self.cfg["speed_mult"] * (1.25 if self.is_titan else 1.0)
        if arcade.key.A in keys or arcade.key.LEFT in keys:
            self.vx = -move_speed
            self.facing = -1
        elif arcade.key.D in keys or arcade.key.RIGHT in keys:
            self.vx = move_speed
            self.facing = 1
        else:
            self.vx *= 0.85

        if self.grapple_active and not self.is_titan and self.gas > 0:
            dx = self.grapple_x - self.x
            dy = self.grapple_y - self.y
            dist = math.hypot(dx, dy)
            pull_speed = min(680.0, 520.0 * self.cfg["speed_mult"])
            if dist > 48:
                target_vx = (dx / dist) * pull_speed
                target_vy = (dy / dist) * (pull_speed * 0.78)
                self.vx += (target_vx - self.vx) * min(1.0, 7.5 * dt)
                self.vy += (target_vy - self.vy) * min(1.0, 7.5 * dt)
            else:
                self.vx *= 0.80
                self.vy *= 0.65

            self.vy = max(-450.0, min(420.0, self.vy))
            self.facing = 1 if dx >= 0 else -1
            self.gas = max(0.0, self.gas - 14.0 * self.cfg["gas_save"] * dt)
        else:
            self.grapple_active = False
            self.vy -= GRAVITY * 60.0 * dt
            self.vy = max(-850.0, self.vy)

        self.x += self.vx * dt
        self.y += self.vy * dt

        half_h = 84 if self.is_titan else 42
        if self.y >= CEILING_Y - half_h:
            self.y = CEILING_Y - half_h
            if self.vy > 0:
                self.vy = 0.0

        if self.y <= GROUND_Y + half_h:
            self.y = GROUND_Y + half_h
            self.vy = 0.0
            self.stamina = min(100.0, self.stamina + 16.0 * dt)

        self.x = max(50.0, min(WORLD_WIDTH - 50.0, self.x))

    def _get_active_texture(self):
        dir_key = "right" if self.facing >= 0 else "left"

        if self.is_titan and self.bank.attack_titan_states:
            if self.attack_timer > 0:
                st = "attack"
            elif abs(self.vx) > 30:
                st = "run"
            else:
                st = "idle"
            frames = self.bank.attack_titan_states.get(st, {}).get(dir_key) or \
                     self.bank.attack_titan_states.get("idle", {}).get(dir_key, [])
            if frames:
                idx = int(self.anim_time * 7) % len(frames)
                return frames[idx], 132, 178

        states = self.bank.char_states.get(self.char_id, {})
        if self.whirlwind_timer > 0 and "whirlwind" in states:
            st = "whirlwind"
        elif self.invuln_timer > 0.55 and "hurt" in states:
            st = "hurt"
        elif self.attack_timer > 0 and "attack" in states:
            st = "attack"
        elif (self.grapple_active or self.y > GROUND_Y + 55) and "aerial" in states:
            st = "aerial"
        elif abs(self.vx) > 35 and "run" in states:
            st = "run"
        else:
            st = "idle"

        frames = states.get(st, {}).get(dir_key) or states.get("idle", {}).get(dir_key, [])
        if frames:
            fps = 10 if st in ("attack", "aerial", "whirlwind") else 6
            idx = int(self.anim_time * fps) % len(frames)
            return frames[idx], 90, 96
        return None, 90, 96

    def sync_sprite(self, screen_x):
        if self.sprite is None:
            return False
        tex, w, h = self._get_active_texture()
        if tex is None:
            return False
        if tex is not self.current_tex:
            self.sprite.texture = tex
            self.current_tex = tex

        self.sprite.center_x = screen_x
        self.sprite.center_y = self.y + 4
        self.sprite.width = w
        self.sprite.height = h
        if self.whirlwind_timer > 0:
            self.sprite.angle = self.whirlwind_timer * 1080
        elif self.grapple_active and not self.is_titan:
            self.sprite.angle = -14 * self.facing
        else:
            self.sprite.angle = 0

        self.sprite.alpha = 110 if (self.invuln_timer > 0 and int(self.invuln_timer * 14) % 2 == 0) else 255
        return True

    def draw_effects(self, screen_x, screen_gx):
        if self.grapple_active:
            arcade.draw_line(screen_x, self.y + 8, screen_gx, self.grapple_y, (225, 232, 240), 2.5)
            arcade.draw_circle_filled(screen_gx, self.grapple_y, 5, (255, 215, 80))

        if self.whirlwind_timer > 0:
            arcade.draw_circle_outline(screen_x, self.y, 72, (165, 235, 255), 3.5)
            arcade.draw_circle_outline(screen_x, self.y, 52, (255, 255, 255), 2.5)

        if self.attack_timer > 0:
            if self.is_titan:
                arcade.draw_circle_filled(screen_x + self.facing * 65, self.y + 20, 38, (255, 215, 70, 170))
            else:
                start_a = -45 if self.facing == 1 else 135
                arcade.draw_arc_outline(screen_x, self.y + 8, 136, 114, (190, 240, 255), start_a, start_a + 90, 4)

        if self.drink_timer > 0:
            draw_canteen_icon(screen_x, self.y + 58, 0.9)


class Titan:
    SPECS = {
        "pure_runner":   {"name": "Аномальный бегун", "hp": 110, "w": 68, "h": 124, "speed": 175, "dmg": 15, "col": (228, 178, 148)},
        "pure_crawler":  {"name": "Ползучий титан",   "hp": 95,  "w": 96, "h": 78,  "speed": 205, "dmg": 14, "col": (218, 168, 140)},
        "pure_jumper":   {"name": "Прыгающий аномал", "hp": 120, "w": 70, "h": 122, "speed": 160, "dmg": 16, "col": (232, 182, 152)},
        "pure_big":      {"name": "15-метровый титан","hp": 190, "w": 96, "h": 175, "speed": 100, "dmg": 22, "col": (214, 164, 136)},
        "female_titan":  {"name": "Женская особь",    "hp": 340, "w": 90, "h": 178, "speed": 165, "dmg": 26, "col": (235, 175, 162)},
        "beast_titan":   {"name": "Звероподобный",    "hp": 420, "w": 112,"h": 198, "speed": 105, "dmg": 30, "col": (118, 86, 62)},
        "armored_titan": {"name": "Бронированный",    "hp": 480, "w": 102,"h": 182, "speed": 145, "dmg": 32, "col": (195, 165, 132)},
        "colossal_titan":{"name": "Колоссальный титан","hp": 750,"w": 175,"h": 325, "speed": 50,  "dmg": 40, "col": (188, 58, 48)},
    }

    def __init__(self, t_type, x, sprite_bank):
        self.t_type = t_type
        spec = self.SPECS[t_type]
        self.name = spec["name"]
        self.max_hp = float(spec["hp"])
        self.hp = self.max_hp
        self.w = spec["w"]
        self.h = spec["h"]
        self.speed = spec["speed"]
        self.dmg = spec["dmg"]
        self.col = spec["col"]
        self.bank = sprite_bank

        self.x = float(x)
        self.y = float(GROUND_Y + self.h / 2)
        self.vx = 0.0
        self.vy = 0.0
        self.facing = -1
        self.anim_time = random.uniform(0, 5)
        self.special_cd = 3.0
        self.steam_timer = 0.0
        self.hit_flash = 0.0
        self.attack_anim_timer = 0.0

        self.sprite = None
        self.current_tex = None
        states = self.bank.titan_states.get(self.t_type, {})
        idle_frames = states.get("idle", {}).get("left", [])
        if idle_frames:
            self.sprite = arcade.Sprite(idle_frames[0])
            self.current_tex = idle_frames[0]

    def update(self, dt, player):
        self.anim_time += dt
        self.special_cd -= dt
        if self.steam_timer > 0:
            self.steam_timer = max(0.0, self.steam_timer - dt)
        if self.hit_flash > 0:
            self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.attack_anim_timer > 0:
            self.attack_anim_timer = max(0.0, self.attack_anim_timer - dt)

        dx = player.x - self.x
        self.facing = 1 if dx >= 0 else -1
        if abs(dx) > self.w * 0.45:
            self.x += self.facing * self.speed * dt
        else:
            self.attack_anim_timer = 0.35

        self.x += self.vx * dt
        self.vx *= 0.85

        if self.t_type == "pure_jumper" and self.special_cd <= 0 and self.y <= GROUND_Y + self.h / 2 + 2:
            self.vy = 430.0
            self.special_cd = 3.4
        elif self.t_type == "colossal_titan" and self.special_cd <= 0 and abs(dx) < 260:
            self.steam_timer = 1.4
            self.attack_anim_timer = 1.4
            self.special_cd = 5.5

        self.vy -= GRAVITY * 55.0 * dt
        self.y += self.vy * dt
        if self.y <= GROUND_Y + self.h / 2:
            self.y = GROUND_Y + self.h / 2
            self.vy = 0.0

        self.x = max(80.0, min(WORLD_WIDTH - 80.0, self.x))

    def sync_sprite(self, screen_x):
        if self.sprite is None:
            return False
        dir_key = "right" if self.facing >= 0 else "left"
        states = self.bank.titan_states.get(self.t_type, {})
        if self.attack_anim_timer > 0 and "attack" in states:
            st = "attack"
        elif "walk" in states:
            st = "walk"
        else:
            st = "idle"

        frames = states.get(st, {}).get(dir_key) or states.get("idle", {}).get(dir_key, [])
        if not frames:
            return False

        idx = int(self.anim_time * 5) % len(frames)
        tex = frames[idx]
        if tex is not self.current_tex:
            self.sprite.texture = tex
            self.current_tex = tex

        self.sprite.center_x = screen_x
        self.sprite.center_y = self.y + 4
        self.sprite.width = self.w * 1.35
        self.sprite.height = self.h * 1.15
        return True

    def draw_overlays(self, screen_x):
        if self.steam_timer > 0:
            arcade.draw_circle_filled(screen_x, self.y, 230, (255, 220, 210, 110))
        if self.hit_flash > 0:
            draw_rect_filled(screen_x, self.y, self.w * 0.85, self.h * 0.9, (255, 90, 90, 120))

        bar_y = self.y + self.h / 2 + 18
        ratio = max(0.0, self.hp / self.max_hp)
        draw_rect_filled(screen_x, bar_y, 74, 8, (40, 20, 20))
        draw_rect_lrbt(screen_x - 37, screen_x - 37 + 74 * ratio, bar_y - 4, bar_y + 4, (225, 52, 52))
        nape_x = screen_x - self.facing * (self.w * 0.25)
        nape_y = self.y + self.h * 0.36
        arcade.draw_circle_outline(nape_x, nape_y, 12, (255, 225, 65), 2)


class Pickup:
    def __init__(self, kind, x, y, sprite_bank=None):
        self.kind = kind
        self.x = x
        self.y = y
        self.collected = False
        self.bank = sprite_bank

    def draw(self):
        if self.collected:
            return
        if self.bank and self.kind in self.bank.prop_textures:
            draw_texture_compat(self.bank.prop_textures[self.kind], self.x, self.y, 34, 34)
            return
        if self.kind == "medkit":
            draw_medkit_icon(self.x, self.y, 1.0)
        elif self.kind == "gas":
            draw_silver_gas_icon(self.x, self.y, 1.0)
        elif self.kind == "blades":
            draw_single_edge_blade_icon(self.x, self.y, 1.0)
        else:
            draw_canteen_icon(self.x, self.y, 1.0)


class AoTGameWindow(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)
        generate_wav_assets()
        self.bank = SpriteBank()

        self.snd_odm = arcade.load_sound(os.path.join(SOUND_DIR, "odm.wav"))
        self.snd_slash = arcade.load_sound(os.path.join(SOUND_DIR, "slash.wav"))
        self.snd_roar = arcade.load_sound(os.path.join(SOUND_DIR, "roar.wav"))
        self.snd_pickup = arcade.load_sound(os.path.join(SOUND_DIR, "pickup.wav"))
        self.snd_drink = arcade.load_sound(os.path.join(SOUND_DIR, "drink.wav"))
        self.snd_bgm = arcade.load_sound(os.path.join(SOUND_DIR, "bgm.wav"))
        play_sound_compat(self.snd_bgm, volume=0.22, loop=True)

        self.state = "MENU"
        self.selected_char = "levi"
        self.unlocked_chapter = load_progress()
        self.current_chapter = CHAPTERS[0]

        self.dialogue_index = 0
        self.dialogue_char_count = 0.0
        self.cutscene_time = 0.0

        self.player = None
        self.titans = []
        self.pickups = []
        self.floating_texts = []
        self.keys_pressed = set()
        self.cam_x = 0.0
        self.battle_spritelist = arcade.SpriteList()

        self.chapter_rects = []
        self.char_rects = []
        self.btn_char_select_rect = (85, 118, 395, 162)

    def start_chapter(self, chap_idx):
        if chap_idx + 1 > self.unlocked_chapter:
            return
        self.current_chapter = CHAPTERS[chap_idx]
        self.dialogue_index = 0
        self.dialogue_char_count = 0.0
        self.cutscene_time = 0.0
        self.state = "CUTSCENE"

    def advance_cutscene(self):
        _, full_text = self.current_chapter["dialogue"][self.dialogue_index]
        if int(self.dialogue_char_count) < len(full_text):
            self.dialogue_char_count = float(len(full_text))
            return

        self.dialogue_index += 1
        self.dialogue_char_count = 0.0
        if self.dialogue_index >= len(self.current_chapter["dialogue"]):
            self.start_battle()

    def start_battle(self):
        self.player = Player(self.selected_char, self.bank)
        self.titans = [Titan(e["type"], e["x"], self.bank) for e in self.current_chapter["enemies"]]

        self.battle_spritelist = arcade.SpriteList()
        for t in self.titans:
            if t.sprite is not None:
                self.battle_spritelist.append(t.sprite)
        if self.player.sprite is not None:
            self.battle_spritelist.append(self.player.sprite)

        self.pickups = []
        self.floating_texts = []
        for px in range(650, WORLD_WIDTH - 300, 480):
            kind = random.choice(["medkit", "gas", "blades", "canteen"])
            py = random.choice([GROUND_Y + 26, GROUND_Y + 185])
            self.pickups.append(Pickup(kind, px, py, self.bank))
        self.cam_x = 0.0
        self.state = "PLAYING"
        play_sound_compat(self.snd_roar, 0.45)

    def perform_attack(self, whirlwind=False):
        if not self.player:
            return
        if whirlwind:
            if not self.player.cfg["whirlwind"] or self.player.stamina < 30:
                return
            self.player.stamina -= 30
            self.player.whirlwind_timer = 0.55
            reach = 175
            mult = 2.4
        else:
            if self.player.attack_timer > 0:
                return
            self.player.attack_timer = 0.28
            reach = 145 if self.player.is_titan else 125
            mult = 2.2 if self.player.is_titan else 1.0

        play_sound_compat(self.snd_slash, 0.55)
        for t in self.titans:
            if t.hp <= 0:
                continue
            dist = math.hypot(t.x - self.player.x, t.y - self.player.y)
            if dist <= reach + t.w * 0.55:
                is_nape = (self.player.y > t.y + t.h * 0.12 or self.player.facing == t.facing)
                nape_bonus = 1.65 if is_nape else 1.0
                dmg = 44.0 * self.player.cfg["dmg_mult"] * mult * nape_bonus
                t.hp -= dmg
                t.hit_flash = 0.18
                t.vx = self.player.facing * 180.0
                self.player.rage = min(100.0, self.player.rage + 28.0)
                lbl = f"КРИТ -{int(dmg)}!" if is_nape else f"-{int(dmg)}"
                col = (255, 225, 65) if is_nape else (255, 110, 110)
                self.floating_texts.append(FloatingText(t.x, t.y + t.h * 0.4, lbl, col))

    def on_update(self, dt):
        if self.state == "CUTSCENE":
            self.cutscene_time += dt
            _, full_text = self.current_chapter["dialogue"][self.dialogue_index]
            if self.dialogue_char_count < len(full_text):
                self.dialogue_char_count = min(float(len(full_text)), self.dialogue_char_count + 34.0 * dt)
            return

        if self.state != "PLAYING" or not self.player:
            return

        self.player.update(dt, self.keys_pressed)
        self.cam_x = max(0.0, min(WORLD_WIDTH - SCREEN_WIDTH, self.player.x - SCREEN_WIDTH * 0.35))

        for ft in self.floating_texts:
            ft.update(dt)
        self.floating_texts = [ft for ft in self.floating_texts if ft.timer > 0]

        for p in self.pickups:
            if not p.collected and math.hypot(p.x - self.player.x, p.y - self.player.y) < 58:
                p.collected = True
                play_sound_compat(self.snd_pickup, 0.5)
                if p.kind == "medkit":
                    self.player.hp = min(self.player.max_hp, self.player.hp + 40)
                    self.floating_texts.append(FloatingText(self.player.x, self.player.y + 40, "+40 HP", (85, 235, 115)))
                elif p.kind == "gas":
                    self.player.gas = min(self.player.max_gas, self.player.gas + 65)
                    self.floating_texts.append(FloatingText(self.player.x, self.player.y + 40, "+65 ГАЗ", (115, 210, 255)))
                elif p.kind == "blades":
                    self.player.rage = min(100.0, self.player.rage + 25)
                    self.floating_texts.append(FloatingText(self.player.x, self.player.y + 40, "+25% ЯРОСТЬ", (255, 215, 75)))
                elif p.kind == "canteen":
                    bonus = 2.0 if self.selected_char == "armin" else 1.0
                    self.player.stamina = min(100.0, self.player.stamina + 50 * bonus)
                    self.floating_texts.append(FloatingText(self.player.x, self.player.y + 40, "+СИЛЫ", (235, 205, 85)))

        alive = 0
        for t in self.titans:
            if t.hp <= 0:
                if t.sprite is not None and t.sprite in self.battle_spritelist:
                    self.battle_spritelist.remove(t.sprite)
                continue
            alive += 1
            t.update(dt, self.player)
            if self.player.invuln_timer <= 0 and self.player.whirlwind_timer <= 0:
                hit_dist = 220 if t.steam_timer > 0 else (t.w * 0.42 + 22)
                if math.hypot(t.x - self.player.x, t.y - self.player.y) < hit_dist:
                    dmg = t.dmg * (0.45 if self.player.is_titan else 1.0)
                    self.player.hp -= dmg
                    self.player.invuln_timer = 1.0
                    self.player.vx = -t.facing * 260.0
                    self.player.vy = 220.0
                    self.floating_texts.append(FloatingText(self.player.x, self.player.y + 40, f"-{int(dmg)} HP", (255, 75, 75)))
                    play_sound_compat(self.snd_roar, 0.45)

        if self.player.hp <= 0:
            self.state = "GAMEOVER"
        elif alive == 0:
            save_progress(self.current_chapter["id"] + 1)
            self.unlocked_chapter = load_progress()
            self.state = "VICTORY"

    def on_draw(self):
        self.clear()
        if self.state == "MENU":
            self._draw_menu()
        elif self.state == "CHAR_SELECT":
            self._draw_char_select()
        elif self.state == "CUTSCENE":
            self._draw_cutscene()
        elif self.state == "PLAYING":
            self._draw_battle()
        elif self.state in ("VICTORY", "GAMEOVER"):
            self._draw_end_screen()

    def _draw_menu(self):
        draw_level_background("trost", 0, self.bank, is_cutscene=True)
        draw_rect_lrbt(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (14, 18, 26, 200))

        if "emblem" in self.bank.prop_textures:
            draw_texture_compat(self.bank.prop_textures["emblem"], 110, 645, 56, 68)
        else:
            draw_wings_emblem(110, 645, 1.15)
        arcade.draw_text("ATTACK ON TITAN: WINGS OF FREEDOM", 170, 648, (245, 222, 145), 26, bold=True)
        arcade.draw_text(
            f"Загружено текстур: {self.bank.loaded_count} | Нажми мышкой по главе или клавишу [1-5]",
            170, 618, (185, 205, 225), 13
        )

        cur_c = CHARACTERS[self.selected_char]
        draw_rect_filled(240, 340, 390, 470, (26, 32, 44, 235))
        draw_rect_outline(240, 340, 390, 470, (215, 185, 95), 2)
        draw_vn_portrait(cur_c["name"], 240, 425, self.bank, is_talking=False, w=220, h=250)
        arcade.draw_text(cur_c["name"], 240, 262, (255, 235, 165), 18, bold=True, anchor_x="center")
        arcade.draw_text(cur_c["title"], 240, 238, (145, 220, 175), 12, anchor_x="center")
        arcade.draw_text(cur_c["desc"], 65, 182, (215, 222, 232), 11, width=350, multiline=True)

        bx1, by1, bx2, by2 = 85, 118, 395, 162
        self.btn_char_select_rect = (bx1, by1, bx2, by2)
        draw_rect_lrbt(bx1, bx2, by1, by2, (46, 118, 68))
        draw_rect_outline((bx1 + bx2) / 2, (by1 + by2) / 2, bx2 - bx1, by2 - by1, (235, 215, 135), 2)
        arcade.draw_text("СМЕНИТЬ БОЙЦА [Клик или C]", (bx1 + bx2) / 2, (by1 + by2) / 2 - 7,
                         (255, 255, 255), 13, bold=True, anchor_x="center")

        self.chapter_rects = []
        for i, ch in enumerate(CHAPTERS):
            cy = 530 - i * 96
            x1, y1, x2, y2 = 470, cy - 38, 1220, cy + 38
            self.chapter_rects.append((i, x1, y1, x2, y2))
            unlocked = (ch["id"] <= self.unlocked_chapter)
            bg_col = (34, 46, 62, 240) if unlocked else (25, 26, 30, 210)
            border_col = (215, 185, 95) if unlocked else (85, 88, 95)
            draw_rect_lrbt(x1, x2, y1, y2, bg_col)
            draw_rect_outline((x1 + x2) / 2, cy, x2 - x1, y2 - y1, border_col, 2)

            status = "ИГРАТЬ ->" if unlocked else "ЗАКРЫТО"
            st_col = (120, 235, 155) if unlocked else (150, 150, 155)
            arcade.draw_text(f"[{ch['id']}] {ch['title']}", x1 + 20, cy + 10, (245, 245, 245), 16, bold=True)
            arcade.draw_text(ch["subtitle"], x1 + 20, cy - 18, (185, 198, 215), 12)
            arcade.draw_text(status, x2 - 22, cy - 6, st_col, 14, bold=True, anchor_x="right")

    def _draw_char_select(self):
        draw_rect_lrbt(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (18, 22, 32))
        arcade.draw_text("ВЫБОР БОЙЦА РАЗВЕДКОРПУСА (Кликни по карточке или нажми 1-4)",
                         SCREEN_WIDTH / 2, 665, (245, 222, 145), 22, bold=True, anchor_x="center")

        self.char_rects = []
        keys_order = ["eren", "levi", "mikasa", "armin"]
        for idx, cid in enumerate(keys_order):
            c = CHARACTERS[cid]
            cx = 185 + idx * 303
            x1, y1, x2, y2 = cx - 135, 115, cx + 135, 625
            self.char_rects.append((cid, x1, y1, x2, y2))

            selected = (self.selected_char == cid)
            draw_rect_lrbt(x1, x2, y1, y2, (36, 48, 66) if selected else (26, 30, 40))
            draw_rect_outline(cx, (y1 + y2) / 2, x2 - x1, y2 - y1,
                              (115, 235, 155) if selected else (130, 135, 145), 3 if selected else 1.5)

            draw_vn_portrait(c["name"], cx, 470, self.bank, is_talking=selected, w=210, h=245)
            arcade.draw_text(f"[{idx + 1}] {c['name']}", cx, 315, (255, 235, 165), 16, bold=True, anchor_x="center")
            arcade.draw_text(c["title"], cx, 290, (140, 215, 175), 11, anchor_x="center")
            arcade.draw_text(f"HP: {c['hp']} | Газ: {c['gas']} | Урон: x{c['dmg_mult']}",
                             cx, 262, (225, 235, 245), 11, anchor_x="center")
            arcade.draw_text(c["desc"], x1 + 16, 175, (205, 215, 225), 11, width=238, multiline=True)

        arcade.draw_text("Нажми [Enter] или кликни по выбранному бойцу, чтобы вернуться в меню",
                         SCREEN_WIDTH / 2, 55, (185, 205, 225), 15, anchor_x="center")

    def _draw_cutscene(self):
        draw_level_background(self.current_chapter["bg"], 0, self.bank, is_cutscene=True)
        draw_rect_lrbt(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (8, 10, 16, 75))

        speaker, full_text = self.current_chapter["dialogue"][self.dialogue_index]
        shown_chars = int(self.dialogue_char_count)
        visible_text = full_text[:shown_chars]
        still_typing = shown_chars < len(full_text)
        mouth_open = still_typing and (int(self.cutscene_time * 9) % 2 == 0)

        draw_rect_filled(220, 345, 276, 316, (18, 22, 32, 215))
        draw_rect_outline(220, 345, 276, 316, (215, 185, 95), 2.5)
        draw_vn_portrait(speaker, 220, 345, self.bank, is_talking=mouth_open, w=264, h=304)

        draw_rect_lrbt(60, SCREEN_WIDTH - 60, 36, 185, (16, 20, 30, 242))
        draw_rect_outline(SCREEN_WIDTH / 2, 110, SCREEN_WIDTH - 120, 148, (215, 185, 95), 2.5)
        arcade.draw_text(speaker, 95, 152, (255, 222, 125), 20, bold=True)
        arcade.draw_text(visible_text, 95, 95, (242, 246, 252), 16, width=SCREEN_WIDTH - 190, multiline=True)

        hint = "Кликни или нажми [SPACE] >>" if not still_typing else "..."
        arcade.draw_text(
            f"Реплика {self.dialogue_index + 1}/{len(self.current_chapter['dialogue'])}   {hint}",
            SCREEN_WIDTH - 90, 50, (150, 225, 175), 12, anchor_x="right"
        )

    def _draw_battle(self):
        draw_level_background(self.current_chapter["bg"], self.cam_x, self.bank, is_cutscene=False)

        for p in self.pickups:
            if not p.collected:
                ox = p.x
                p.x -= self.cam_x
                p.draw()
                p.x = ox

        for t in self.titans:
            if t.hp > 0:
                sx = t.x - self.cam_x
                if not t.sync_sprite(sx):
                    draw_rect_filled(sx, t.y, t.w, t.h, t.col)

        px = self.player.x - self.cam_x
        pgx = self.player.grapple_x - self.cam_x
        has_player_sprite = self.player.sync_sprite(px)

        if len(self.battle_spritelist) > 0:
            self.battle_spritelist.draw()

        if not has_player_sprite:
            draw_rect_filled(px, self.player.y, 26, 52, self.player.cfg["cape_color"])

        for t in self.titans:
            if t.hp > 0:
                t.draw_overlays(t.x - self.cam_x)

        self.player.draw_effects(px, pgx)

        for ft in self.floating_texts:
            arcade.draw_text(ft.text, ft.x - self.cam_x, ft.y, ft.color, 15, bold=True, anchor_x="center")

        draw_rect_lrbt(15, 420, SCREEN_HEIGHT - 135, SCREEN_HEIGHT - 15, (18, 22, 30, 210))
        draw_rect_outline(217, SCREEN_HEIGHT - 75, 405, 120, (215, 185, 95), 1.5)

        draw_medkit_icon(42, SCREEN_HEIGHT - 40, 0.85)
        hp_r = max(0.0, self.player.hp / self.player.max_hp)
        draw_rect_lrbt(75, 315, SCREEN_HEIGHT - 48, SCREEN_HEIGHT - 32, (60, 25, 25))
        draw_rect_lrbt(75, 75 + 240 * hp_r, SCREEN_HEIGHT - 48, SCREEN_HEIGHT - 32, (65, 205, 95))
        arcade.draw_text(f"HP {int(self.player.hp)}/{int(self.player.max_hp)}", 325, SCREEN_HEIGHT - 46, (240, 240, 240), 11)

        draw_silver_gas_icon(42, SCREEN_HEIGHT - 76, 0.72)
        gas_r = max(0.0, self.player.gas / self.player.max_gas)
        draw_rect_lrbt(75, 315, SCREEN_HEIGHT - 84, SCREEN_HEIGHT - 68, (35, 45, 60))
        draw_rect_lrbt(75, 75 + 240 * gas_r, SCREEN_HEIGHT - 84, SCREEN_HEIGHT - 68, (95, 195, 245))
        arcade.draw_text(f"ГАЗ {int(self.player.gas)}/{int(self.player.max_gas)}", 325, SCREEN_HEIGHT - 82, (240, 240, 240), 11)

        draw_canteen_icon(42, SCREEN_HEIGHT - 110, 0.75)
        st_r = max(0.0, self.player.stamina / 100.0)
        draw_rect_lrbt(75, 210, SCREEN_HEIGHT - 117, SCREEN_HEIGHT - 103, (40, 40, 30))
        draw_rect_lrbt(75, 75 + 135 * st_r, SCREEN_HEIGHT - 117, SCREEN_HEIGHT - 103, (235, 195, 65))

        if self.player.cfg["can_shift"]:
            arcade.draw_text(f"Ярость [T]: {int(self.player.rage)}%", 225, SCREEN_HEIGHT - 116, (255, 215, 75), 11, bold=True)
        elif self.player.cfg["whirlwind"]:
            arcade.draw_text("Вихрь Леви: [R]", 225, SCREEN_HEIGHT - 116, (145, 235, 255), 11, bold=True)

        alive_cnt = sum(1 for t in self.titans if t.hp > 0)
        arcade.draw_text(f"Осталось титанов: {alive_cnt}", SCREEN_WIDTH - 240, SCREEN_HEIGHT - 45, (255, 220, 145), 16, bold=True)
        arcade.draw_text("ЛКМ: УПМ | E/ПКМ: Удар | F: Пить | R: Вихрь | T: Титан",
                         SCREEN_WIDTH / 2, 16, (225, 230, 238), 12, anchor_x="center")

    def _draw_end_screen(self):
        draw_rect_lrbt(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (16, 20, 28))
        title = "ГЛАВА ПРОЙДЕНА! СЛЕДУЮЩИЙ УРОВЕНЬ ОТКРЫТ" if self.state == "VICTORY" else "БОЕЦ ПАЛ В СРАЖЕНИИ"
        col = (115, 235, 155) if self.state == "VICTORY" else (235, 85, 85)
        arcade.draw_text(title, SCREEN_WIDTH / 2, 410, col, 28, bold=True, anchor_x="center")
        arcade.draw_text("Нажми [Enter] или [Space], чтобы вернуться в главное меню",
                         SCREEN_WIDTH / 2, 340, (220, 225, 235), 16, anchor_x="center")

    def on_mouse_press(self, x, y, button, modifiers):
        if self.state == "MENU":
            bx1, by1, bx2, by2 = self.btn_char_select_rect
            if bx1 <= x <= bx2 and by1 <= y <= by2:
                self.state = "CHAR_SELECT"
                return
            for idx, x1, y1, x2, y2 in self.chapter_rects:
                if x1 <= x <= x2 and y1 <= y <= y2:
                    self.start_chapter(idx)
                    return

        elif self.state == "CHAR_SELECT":
            for cid, x1, y1, x2, y2 in self.char_rects:
                if x1 <= x <= x2 and y1 <= y <= y2:
                    if self.selected_char == cid:
                        self.state = "MENU"
                    else:
                        self.selected_char = cid
                    return

        elif self.state == "CUTSCENE":
            self.advance_cutscene()

        elif self.state == "PLAYING" and self.player:
            if button == arcade.MOUSE_BUTTON_LEFT:
                self.player.grapple_active = True
                self.player.grapple_x = x + self.cam_x
                self.player.grapple_y = max(GROUND_Y + 90, min(CEILING_Y - 60, y))
                play_sound_compat(self.snd_odm, 0.45)
            elif button == arcade.MOUSE_BUTTON_RIGHT:
                self.perform_attack(whirlwind=False)

    def on_mouse_release(self, x, y, button, modifiers):
        if self.state == "PLAYING" and self.player and button == arcade.MOUSE_BUTTON_LEFT:
            self.player.grapple_active = False
            if self.player.vy > 190.0:
                self.player.vy = 190.0

    def on_key_press(self, symbol, modifiers):
        self.keys_pressed.add(symbol)
        if self.state == "MENU":
            if symbol == arcade.key.C:
                self.state = "CHAR_SELECT"
            elif arcade.key.KEY_1 <= symbol <= arcade.key.KEY_5:
                self.start_chapter(symbol - arcade.key.KEY_1)

        elif self.state == "CHAR_SELECT":
            mapping = {arcade.key.KEY_1: "eren", arcade.key.KEY_2: "levi", arcade.key.KEY_3: "mikasa", arcade.key.KEY_4: "armin"}
            if symbol in mapping:
                self.selected_char = mapping[symbol]
            elif symbol in (arcade.key.ENTER, arcade.key.ESCAPE):
                self.state = "MENU"

        elif self.state == "CUTSCENE":
            if symbol in (arcade.key.SPACE, arcade.key.ENTER):
                self.advance_cutscene()

        elif self.state == "PLAYING" and self.player:
            if symbol == arcade.key.SPACE and self.player.y <= GROUND_Y + 86:
                self.player.vy = 460.0
            elif symbol == arcade.key.E:
                self.perform_attack(whirlwind=False)
            elif symbol == arcade.key.R:
                self.perform_attack(whirlwind=True)
            elif symbol == arcade.key.F and self.player.drink_timer <= 0:
                self.player.drink_timer = 0.85
                mult = 2.0 if self.selected_char == "armin" else 1.0
                self.player.stamina = min(100.0, self.player.stamina + 55.0 * mult)
                self.player.hp = min(self.player.max_hp, self.player.hp + 18.0 * mult)
                play_sound_compat(self.snd_drink, 0.6)
            elif symbol == arcade.key.T and self.player.cfg["can_shift"] and self.player.rage >= 100.0 and not self.player.is_titan:
                self.player.is_titan = True
                self.player.titan_timer = 14.0
                self.player.rage = 0.0
                play_sound_compat(self.snd_roar, 0.7)

        elif self.state in ("VICTORY", "GAMEOVER"):
            if symbol in (arcade.key.ENTER, arcade.key.SPACE):
                self.state = "MENU"

    def on_key_release(self, symbol, modifiers):
        self.keys_pressed.discard(symbol)


def main():
    AoTGameWindow()
    arcade.run()


if __name__ == "__main__":
    main()
