{
  "madera": {
    "nombre": "Madera",
    "descripcion": "Recupera 25% de la vida de la luz. Necesita una luz encendida.",
    "requiere_fosforo": true,
    "efectos": [
      {
        "tipo": "vida_sumar",
        "valor": 0.25
      }
    ]
  },
  "aceite": {
    "nombre": "Aceite",
    "descripcion": "Deja la vida de la luz en 75%, tenga más o menos. Además da +30% de velocidad durante 6 s. Necesita una luz encendida.",
    "requiere_fosforo": true,
    "efectos": [
      {
        "tipo": "vida_fijar",
        "valor": 0.75
      },
      {
        "tipo": "velocidad",
        "multiplicador": 1.3,
        "duracion": 6
      }
    ]
  },
  "cera": {
    "nombre": "Cera",
    "descripcion": "Durante 15 s la luz se gasta más lento: dura casi 3 veces más. Necesita una luz encendida.",
    "requiere_fosforo": true,
    "efectos": [
      {
        "tipo": "consumo_lento",
        "factor": 0.35,
        "duracion": 15
      }
    ]
  },
  "ganzua": {
    "nombre": "Ganzúa",
    "descripcion": "Abre un cofre cercano sin minijuego. Tiene 3 usos y luego se rompe. El cofre sigue teniendo su espera de 3 minutos.",
    "usos": 3,
    "requiere_fosforo": false,
    "efectos": [
      {
        "tipo": "abrir_cofre"
      }
    ]
  },
  "polvora": {
    "nombre": "Pólvora",
    "descripcion": "Durante 20 s, tu luz quema a los enemigos que ilumina (1 de daño por segundo). Necesita una luz encendida.",
    "requiere_fosforo": true,
    "efectos": [
      {
        "tipo": "luz_dano",
        "dano_por_segundo": 1,
        "duracion": 20
      }
    ]
  },
  "resina": {
    "nombre": "Resina",
    "descripcion": "Recupera 90% de la vida de la luz poco a poco, en 8 s. Necesita una luz encendida.",
    "requiere_fosforo": true,
    "efectos": [
      {
        "tipo": "vida_gradual",
        "valor": 0.9,
        "duracion": 8
      }
    ]
  },
  "fosforo": {
    "nombre": "Fósforo",
    "descripcion": "Luz básica. Dura 30 s. Se equipa sola en la casilla aparte y no ocupa espacio del inventario.",
    "tipo": "luz",
    "efectos": [
      {
        "tipo": "encender",
        "luz": "fosforo",
        "vida": 1.0
      }
    ]
  },
  "vela": {
    "nombre": "Vela",
    "descripcion": "Ilumina el doble que el fósforo y dura 60 s. Rompe las puertas grises. Ataca lento, pero cada 20 s entra en furia y ataca muy rápido. Se equipa sola en la casilla aparte.",
    "tipo": "luz",
    "efectos": [
      {
        "tipo": "encender",
        "luz": "vela",
        "vida": 1.0
      }
    ]
  },
  "antorcha": {
    "nombre": "Antorcha",
    "descripcion": "La mejor luz: ilumina el doble que la vela, dura 120 s y ataca el doble de rápido y de fuerte. Rompe las puertas grises. Cada 10 s entra en furia durante 30 s y ataca muy rápido. Se equipa sola en la casilla aparte.",
    "tipo": "luz",
    "efectos": [
      {
        "tipo": "encender",
        "luz": "antorcha",
        "vida": 1.0
      }
    ]
  },
  "hongo_azul": {
    "nombre": "Hongo azul",
    "descripcion": "Da 25% de escudo. El escudo no se gasta con el tiempo.",
    "requiere_fosforo": false,
    "efectos": [
      {
        "tipo": "escudo_sumar",
        "valor": 0.25
      }
    ]
  },
  "repelente": {
    "nombre": "Repelente de mosquitos",
    "descripcion": "Durante 1:45 min, los mosquitos no se acercan a tu luz y los que estén pegados se sueltan. No los mata. Necesita una luz encendida.",
    "requiere_fosforo": true,
    "efectos": [
      {
        "tipo": "repelente",
        "duracion": 105
      }
    ]
  },
  "iman": {
    "nombre": "Imán",
    "descripcion": "Durante 7 min, atrae solo los objetos cercanos: monedas, gemas e items sueltos. Tecla O: enciende y apaga. Apagado no gasta tiempo y permite soltar items.",
    "requiere_fosforo": false,
    "efectos": [
      {
        "tipo": "iman",
        "duracion": 420
      }
    ]
  },
  "esfera": {
    "nombre": "Esfera de vidrio",
    "descripcion": "Durante 2 min, tu luz tiene 25% más de radio e ilumina una zona mayor. Necesita una luz encendida.",
    "requiere_fosforo": true,
    "efectos": [
      {
        "tipo": "luz_radio",
        "multiplicador": 1.25,
        "duracion": 120
      }
    ]
  },
  "mapa": {
    "nombre": "Mapa",
    "descripcion": "Mantén click derecho con el mapa elegido para ver la dungeon: te marca dónde estás, qué cofres están listos (y cuánto falta para el próximo) y en qué oleada vas en cada zona. No se gasta.",
    "requiere_fosforo": false,
    "max_pila": 1,
    "efectos": []
  },
  "bolsa": {
    "nombre": "Bolsa",
    "descripcion": "No va al inventario. Arrástrala con click izquierdo mantenido. Click derecho: ver lo de adentro. Tiene 4 casillas de 15 unidades. Si estás al lado, lo que sueltas con Q, Shift + Q o Ctrl + Q va adentro. Lo guardado no vence.",
    "requiere_fosforo": false,
    "efectos": []
  },
  "cofre": {
    "nombre": "Cofre",
    "descripcion": "Elígelo y haz click en el mapa para colocarlo. Solo se recoge con el martillo. Click derecho: abrirlo. Tiene 8 casillas de 15 unidades. Si estás al lado, lo que sueltas con Q, Shift + Q o Ctrl + Q va adentro. Lo guardado no vence.",
    "requiere_fosforo": false,
    "efectos": []
  },
  "faro": {
    "nombre": "Candil",
    "descripcion": "No va al inventario: el vendedor lo deja en el piso. Arrástralo con click izquierdo mantenido. Ilumina un poco y, si estás cerca, recupera 2% de vida de tu luz por segundo. Los mosquitos no entran en su luz. Dura 90 s (máximo 240 s): elige cera y presiona F o click derecho cerca para sumar 30 s.",
    "requiere_fosforo": false,
    "efectos": []
  },
  "fogata": {
    "nombre": "Fogata",
    "descripcion": "Elígela y haz click en el mapa para colocarla. Solo se recoge con el martillo. Ilumina mucho y, si estás cerca, recupera vida de tu luz. Empieza con 10 min (máximo 30 min). Se alimenta con madera: elígela y presiona F o click derecho cerca. Cada madera suma 2 min.",
    "requiere_fosforo": false,
    "efectos": []
  },
  "martillo": {
    "nombre": "Martillo",
    "descripcion": "Herramienta: no se gasta. Con el martillo elegido, haz click sobre un cofre, fogata, basurero, yunque, máquina o ruleta colocados para soltarlos en el piso. Arrástralos con click izquierdo mantenido y al soltarlos quedan fijos. Lo que tengan adentro cae al piso.",
    "requiere_fosforo": false,
    "max_pila": 1
  },
  "gelea": {
    "nombre": "Gelea",
    "descripcion": "Cura 15%, 45% u 88% de la vida de la luz, al azar. El 88% es raro. La sueltan los slimes. Necesita una luz encendida.",
    "requiere_fosforo": true,
    "efectos": [
      {
        "tipo": "vida_azar",
        "opciones": [
          0.15,
          0.45,
          0.88
        ],
        "pesos": [
          55,
          33,
          12
        ]
      }
    ]
  },
  "hongo_amarillo": {
    "nombre": "Hongo amarillo",
    "descripcion": "Muy raro: solo sale de los cofres. Te rodea un escudo amarillo durante 8 s: no recibes daño mientras dure.",
    "requiere_fosforo": false,
    "efectos": [
      {
        "tipo": "escudo_amarillo",
        "duracion": 8
      }
    ]
  },
  "tacho": {
    "nombre": "Basurero",
    "descripcion": "Elígelo y haz click en el mapa para colocarlo. Solo se recoge con el martillo. Elige un objeto y haz click sobre el basurero para borrar 1 unidad. Ctrl + click borra toda la casilla. Borra todo, incluso la luz equipada.",
    "requiere_fosforo": false,
    "efectos": []
  },
  "pocion_ascua": {
    "nombre": "Poción de ascua",
    "descripcion": "Queda activa 3 min. Si tu luz se apaga en ese tiempo, se reenciende sola con 60% de vida y la poción se gasta.",
    "tipo": "pocion",
    "requiere_fosforo": false,
    "max_pila": 1,
    "efectos": [
      {
        "tipo": "pocion_ascua",
        "duracion": 180,
        "vida": 0.6
      }
    ]
  },
  "pocion_invisibilidad": {
    "nombre": "Poción de invisibilidad",
    "descripcion": "Durante 20 s eres invisible: los enemigos no te ven a ti ni a tu luz. Se rompe si atacas con golpe o bola de fuego.",
    "tipo": "pocion",
    "requiere_fosforo": false,
    "max_pila": 1,
    "efectos": [
      {
        "tipo": "pocion_invisibilidad",
        "duracion": 20
      }
    ]
  },
  "pocion_velocidad": {
    "nombre": "Poción de velocidad",
    "descripcion": "Velocidad x1.6 durante 10 s, pero tu luz se gasta 25% más rápido.",
    "tipo": "pocion",
    "requiere_fosforo": false,
    "max_pila": 1,
    "efectos": [
      {
        "tipo": "pocion_velocidad",
        "multiplicador": 1.6,
        "duracion": 10,
        "consumo": 1.25
      }
    ]
  },
  "pocion_ira": {
    "nombre": "Poción de ira",
    "descripcion": "Durante 15 s haces +50% de daño y atacas sin gastar luz, con golpes y con bolas de fuego.",
    "tipo": "pocion",
    "requiere_fosforo": false,
    "max_pila": 1,
    "efectos": [
      {
        "tipo": "pocion_ira",
        "duracion": 15,
        "dano": 1.5
      }
    ]
  },
  "yunque": {
    "nombre": "Yunque",
    "descripcion": "Elígelo y haz click en el mapa para colocarlo. Solo se recoge con el martillo (las mejoras no se pierden). Click derecho: abrirlo. No abre si hay enemigos cerca. Mejora solo la antorcha con monedas y monedas de gelea. Tiene 3 engarces activos que cambias gratis cada vez que lo abres.",
    "requiere_fosforo": false,
    "max_pila": 3,
    "efectos": []
  },
  "maquina": {
    "nombre": "Máquina de gelea",
    "descripcion": "Elígela y haz click en el mapa para colocarla. Solo se suelta con el martillo (lo de adentro cae al piso). Click derecho: abrirla. Convierte 2 geleas en 1 moneda de gelea cada 30 s (caben 10 geleas). Cobra las monedas en su panel y gástalas en el yunque.",
    "requiere_fosforo": false,
    "max_pila": 3,
    "efectos": []
  },
  "ruleta": {
    "nombre": "Ruleta",
    "descripcion": "Elígela y haz click en el mapa para colocarla. Solo se suelta con el martillo. Click derecho: abrirla. No abre si hay enemigos cerca. Apuesta monedas o monedas de gelea: rojo y negro duplican (45% cada uno) y verde multiplica por 6 (10%). Si pierdes, pierdes lo apostado. Apuesta: de 10 a 5000 monedas, o de 1 a 100 de gelea.",
    "requiere_fosforo": false,
    "max_pila": 3,
    "efectos": []
  },
  "gelea_elastica": {
    "nombre": "Gelea elástica",
    "descripcion": "Lánzala hacia donde apuntes con el mouse: rebota en las paredes hasta 3 veces y pega a los enemigos que toca. No necesita luz.",
    "efectos": [
      {
        "tipo": "lanzar_elastica"
      }
    ]
  },
  "cristal_rojo": {
    "nombre": "Cristal rojo",
    "descripcion": "Un cristal que brilla rojo. Por ahora no sirve para nada."
  },
  "cana1": {
    "nombre": "Caña 1",
    "descripcion": "Una caña de pescar. Por ahora no hace nada. Solo puedes llevar 1 por casilla.",
    "requiere_fosforo": false,
    "max_pila": 1,
    "efectos": []
  },
  "cana2": {
    "nombre": "Caña 2",
    "descripcion": "Una caña de pescar. Por ahora no hace nada. Solo puedes llevar 1 por casilla.",
    "requiere_fosforo": false,
    "max_pila": 1,
    "efectos": []
  },
  "cana3": {
    "nombre": "Caña 3",
    "descripcion": "Una caña de pescar. Por ahora no hace nada. Solo puedes llevar 1 por casilla.",
    "requiere_fosforo": false,
    "max_pila": 1,
    "efectos": []
  }
}