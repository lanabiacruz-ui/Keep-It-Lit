"""Buffer de entrada: recuerda un click un instante.

Si apretas el boton de pegar (o disparar) un poquito antes de que el golpe
este listo, el click no se pierde: queda guardado y sale en cuanto se puede.
Antes, un click durante el golpe o su espera se tiraba a la basura y habia que
volver a apretar, que es lo que hace que pegar se sienta "duro".

Reglas, para que nunca moleste:
  - guarda UN solo click (apretar 5 veces seguidas no encola 5 golpes);
  - se vence solo a los `window` segundos, asi que nunca sale un golpe viejo
    que ya no querias;
  - no reemplaza al anti-spam (core/anti_spam.py): el click ya pasa por el
    anti-spam cuando se aprieta; esto solo decide CUANDO se ejecuta.

No importa pygame: solo mide tiempo, asi que se puede probar suelto.
"""


class InputBuffer:

    def __init__(self, window):

        self.window = float(window)
        self.left = 0.0

    @property
    def armed(self):
        """True si hay un click guardado esperando."""

        return self.left > 0.0

    def arm(self):
        """Guarda un click (si ya habia uno, solo renueva el plazo)."""

        self.left = self.window

    def clear(self):

        self.left = 0.0

    def tick(self, dt, ready):
        """Avanza el reloj. Devuelve True si hay que ejecutar el click guardado
        ahora (estaba guardado y `ready` ya es verdadero)."""

        if self.left <= 0.0:
            return False

        if ready:
            self.left = 0.0
            return True

        self.left = max(0.0, self.left - dt)

        return False