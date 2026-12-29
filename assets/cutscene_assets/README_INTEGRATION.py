# Инструкция по подключению ассетов кат-сцен в aot_arcade_game.py
# 1. Скопируйте папки `backgrounds` и `portraits` в директорию `aot_game_assets/`.
# 2. В класс AoTGame добавьте загрузку текстур и таймер анимации рта:
#
#    self.mouth_timer = 0.0
#    self.vn_bgs = {
#        name: arcade.load_texture(f"aot_game_assets/backgrounds/{name}.png")
#        for name in ["trost", "forest", "utgard", "snow", "colossal"]
#    }
#    self.vn_portraits = {
#        f"{cid}_{state}": arcade.load_texture(f"aot_game_assets/portraits/{cid}_{state}.png")
#        for cid in ["eren", "mikasa", "levi", "armin", "erwin", "pixis"]
#        for state in ["closed", "open"]
#    }
#
# 3. В on_update(self, dt):
#    if self.mode == "cutscene":
#        self.mouth_timer += dt
#
# 4. В on_draw() для режима self.mode == "cutscene":
#    arcade.draw_texture_rect(self.vn_bgs[ch["bg"]], arcade.LBWH(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))
#    is_talking = int(self.mouth_timer * 7) % 2 == 0
#    tex_key = f"{speaker_id}_{'open' if is_talking else 'closed'}"
#    arcade.draw_texture_rect(self.vn_portraits[tex_key], arcade.LBWH(70, 170, 360, 480))
