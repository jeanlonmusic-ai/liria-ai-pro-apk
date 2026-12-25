from kivy.uix.button import Button
from kivy.graphics import Color, RoundedRectangle, Line

class BotonPro(Button):
    def __init__(self, bg_color=(0.14, 0.52, 0.92, 1), border_color=None, radius=16, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.bg_normal = bg_color
        self.bg_pressed = (
            min(1.0, bg_color[0] * 1.25 + 0.06),
            min(1.0, bg_color[1] * 1.25 + 0.06),
            min(1.0, bg_color[2] * 1.25 + 0.06),
            1
        )
        self.border_normal = border_color or (
            min(1.0, bg_color[0] + 0.35),
            min(1.0, bg_color[1] + 0.35),
            min(1.0, bg_color[2] + 0.35),
            0.75
        )
        self.border_pressed = (1, 1, 1, 0.95)
        self.radius = [radius]
        self.bold = True
        self._offset_y = 0

        with self.canvas.before:
            self.shadow_col = Color(0, 0, 0, 0.45)
            self.shadow_rect = RoundedRectangle(pos=(self.x, self.y - 3), size=self.size, radius=self.radius)
            self.col_instruction = Color(*self.bg_normal)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=self.radius)
            self.glass_col = Color(1, 1, 1, 0.12)
            self.glass_rect = RoundedRectangle(
                pos=(self.x + 2, self.y + self.height * 0.5),
                size=(max(1, self.width - 4), max(1, self.height * 0.46)),
                radius=[radius, radius, 4, 4]
            )
            self.borde_col_inst = Color(*self.border_normal)
            self.borde = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, radius), width=1.4)

        self.bind(pos=self._actualizar_forma, size=self._actualizar_forma, state=self._actualizar_estado)

    def _actualizar_forma(self, *args):
        y_actual = self.y - self._offset_y
        self.shadow_rect.pos = (self.x, self.y - 3)
        self.shadow_rect.size = self.size
        self.rect.pos = (self.x, y_actual)
        self.rect.size = self.size
        self.glass_rect.pos = (self.x + 3, y_actual + self.height * 0.52)
        self.glass_rect.size = (max(1, self.width - 6), max(1, self.height * 0.42))
        self.borde.rounded_rectangle = (self.x, y_actual, self.width, self.height, self.radius[0])

    def _actualizar_estado(self, instance, value):
        if value == "down":
            self._offset_y = 2
            self.col_instruction.rgba = self.bg_pressed
            self.borde_col_inst.rgba = self.border_pressed
        else:
            self._offset_y = 0
            self.col_instruction.rgba = self.bg_normal
            self.borde_col_inst.rgba = self.border_normal
        self._actualizar_forma()
