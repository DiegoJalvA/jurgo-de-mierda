# =================== JUEGO DE MEMORIA EDUCATIVO 1VS1 ===================
import pygame
import sys
import random
import socket
import threading
import pickle
import time
import string
import os
import json
from pygame import mixer

# ---------------- CONSTANTES ----------------
WIDTH, HEIGHT = 1000, 700
FPS = 60
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (200, 200, 200)
LIGHTGRAY = (230, 230, 230)
RED = (220, 0, 0)
GREEN = (0, 180, 0)
BLUE = (0, 120, 255)
LIGHTBLUE = (173, 216, 230)
YELLOW = (255, 225, 0)
PURPLE = (180, 0, 255)
ORANGE = (255, 165, 0)
CARD_COLOR = (100, 150, 255)
CARD_FLIPPED_COLOR = (200, 230, 255)
CARD_MATCHED_COLOR = (150, 255, 150)
BUTTON_COLOR = (80, 180, 80)
BUTTON_HOVER_COLOR = (100, 220, 100)
BUTTON_ALT_COLOR = (70, 130, 200)
BUTTON_ALT_HOVER = (90, 160, 230)
BUTTON_TEXT_COLOR = WHITE
SCREEN_BG = (240, 245, 255)
DIALOG_BG = (250, 250, 255)
FONT_NAME = "Arial"

# ---------------- CONSTANTES DE VALIDACIÓN ----------------
CONNECTION_TIMEOUT = 10  # segundos
MAX_NAME_LENGTH = 15
MAX_CARD_TEXT_LENGTH = 20
VALID_MODES = ["País-Capital", "Matemáticas", "Español-Inglés"]
VALID_DIFFICULTIES = ["Fácil", "Medio", "Difícil"]
MIN_PORT = 1024
MAX_PORT = 65535
DEFAULT_PORT = 5555

# ---------------- INICIALIZACIÓN PYGAME ----------------
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Juego de Memoria Educativo 1VS1")
clock = pygame.time.Clock()

# ---------------- FUNCIONES DE CODIFICACIÓN IP ----------------
def obtener_ip_local():
    """Obtiene la IP local del dispositivo"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

def ip_a_codigo(ip):
    """Convierte IP a un código de 5 caracteres"""
    try:
        # Convertir IP a número
        partes = ip.split('.')
        num = int(partes[0]) * 256**3 + int(partes[1]) * 256**2 + int(partes[2]) * 256 + int(partes[3])
        # Convertir número a base36 (letras + dígitos)
        caracteres = string.ascii_uppercase + string.digits
        codigo = ""
        for _ in range(5):
            num, resto = divmod(num, len(caracteres))
            codigo = caracteres[resto] + codigo
        return codigo
    except:
        # Respuesta por defecto para IPs inválidas
        return "AAAAA"

def codigo_a_ip(codigo):
    """Convierte un código de vuelta a IP"""
    try:
        caracteres = string.ascii_uppercase + string.digits
        num = 0
        for c in codigo:
            num = num * len(caracteres) + caracteres.index(c)
        # Convertir número a IP
        partes = []
        for _ in range(4):
            partes.append(str(num & 0xFF))
            num >>= 8
        return ".".join(partes[::-1])
    except:
        # Respuesta por defecto para códigos inválidos
        return "127.0.0.1"

# ---------------- INICIALIZACIÓN DE SONIDO ----------------
flip_sound = None
match_sound = None
win_sound = None
click_sound = None
background_music = None
try:
    mixer.init()
    if os.path.exists("flip.wav"):
        flip_sound = mixer.Sound("flip.wav")
    if os.path.exists("match.wav"):
        match_sound = mixer.Sound("match.wav")
    if os.path.exists("win.wav"):
        win_sound = mixer.Sound("win.wav")
    if os.path.exists("click.wav"):
        click_sound = mixer.Sound("click.wav")
    if os.path.exists("background.mp3"):
        background_music = "background.mp3"
        mixer.music.load(background_music)
        mixer.music.set_volume(0.5)
        mixer.music.play(-1)
except Exception as e:
    print(f"Advertencia: No se pudieron cargar los sonidos: {e}")

# ---------------- FUNCIONES DE VALIDACIÓN ----------------
def validar_nombre(nombre):
    """Valida que el nombre sea adecuado"""
    if not nombre or not nombre.strip():
        return "Jugador"
    # Eliminar caracteres potencialmente problemáticos
    nombre = ''.join(c for c in nombre if c.isalnum() or c in " _-")
    return nombre.strip()[:MAX_NAME_LENGTH]

def validar_texto_carta(texto):
    """Valida y trunca texto de cartas si es muy largo"""
    if not texto:
        return " "
    texto = str(texto)
    if len(texto) > MAX_CARD_TEXT_LENGTH:
        return texto[:MAX_CARD_TEXT_LENGTH-3] + "..."
    return texto

def validar_modo(modo):
    """Valida que el modo sea uno de los permitidos"""
    return modo if modo in VALID_MODES else VALID_MODES[0]

def validar_dificultad(dificultad):
    """Valida que la dificultad sea una de las permitidas"""
    return dificultad if dificultad in VALID_DIFFICULTIES else VALID_DIFFICULTIES[0]

def validar_puerto(puerto):
    """Valida que el puerto esté en el rango permitido"""
    try:
        puerto = int(puerto)
        return MIN_PORT <= puerto <= MAX_PORT
    except ValueError:
        return False

# ---------------- CARGAR/CREAR RÉCORDS ----------------
def load_highscores():
    try:
        if os.path.exists("highscores.json"):
            with open("highscores.json", "r", encoding='utf-8') as f:
                return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError):
        pass
    return {"País-Capital": 0, "Matemáticas": 0, "Español-Inglés": 0}

def save_highscore(mode, score):
    highscores = load_highscores()
    if score > highscores.get(mode, 0):
        highscores[mode] = score
        try:
            with open("highscores.json", "w", encoding='utf-8') as f:
                json.dump(highscores, f, ensure_ascii=False)
            return True
        except IOError:
            pass
    return False

# ---------------- GENERAR CARTAS ----------------
def generar_cartas(modo, dificultad):
    cartas = []
    total = 9 if dificultad == "Fácil" else 16 if dificultad == "Medio" else 25
    if modo == "País-Capital":
        paises = {
            "Quito": "Ecuador", "Lima": "Perú", "Bogotá": "Colombia", 
            "Santiago": "Chile", "Buenos Aires": "Argentina", "Brasilia": "Brasil",
            "Caracas": "Venezuela", "Montevideo": "Uruguay", "Asunción": "Paraguay",
            "La Paz": "Bolivia", "Ciudad de México": "México", "San José": "Costa Rica",
            "Panamá": "Panamá", "Havana": "Cuba", "Madrid": "España", "Lisboa": "Portugal",
            "París": "Francia", "Roma": "Italia", "Berlín": "Alemania", "Tokio": "Japón",
            "Beijing": "China", "Nueva Delhi": "India", "Washington D.C.": "EEUU",
            "Ottawa": "Canadá", "Canberra": "Australia"
        }
        items = random.sample(list(paises.items()), total // 2)
        for p, c in items:
            cartas.append({
                "front": validar_texto_carta(p), 
                "back": validar_texto_carta(c), 
                "flipped": False, 
                "matched": False
            })
            cartas.append({
                "front": validar_texto_carta(c), 
                "back": validar_texto_carta(p), 
                "flipped": False, 
                "matched": False
            })
    elif modo == "Matemáticas":
        operaciones = []
        for _ in range(total // 2):
            a = random.randint(1, 10)
            b = random.randint(1, 10)
            op = random.choice(["+", "-", "*"])
            if op == "+": 
                res = a + b
            elif op == "-": 
                res = a - b
                # Asegurar que el resultado no sea negativo
                if res < 0:
                    a, b = b, a
                    res = a - b
            elif op == "*": 
                res = a * b
            operaciones.append((f"{a} {op} {b}", str(res)))
        for op, res in operaciones:
            cartas.append({
                "front": validar_texto_carta(op), 
                "back": validar_texto_carta(res), 
                "flipped": False, 
                "matched": False
            })
            cartas.append({
                "front": validar_texto_carta(res), 
                "back": validar_texto_carta(op), 
                "flipped": False, 
                "matched": False
            })
    elif modo == "Español-Inglés":
        palabras = {
            "Casa": "House", "Perro": "Dog", "Gato": "Cat", "Agua": "Water", 
            "Sol": "Sun", "Luna": "Moon", "Cielo": "Sky", "Fuego": "Fire", 
            "Libro": "Book", "Escuela": "School", "Amigo": "Friend", 
            "Familia": "Family", "Comida": "Food", "Ciudad": "City", 
            "País": "Country", "Música": "Music", "Auto": "Car", "Avión": "Plane",
            "Tren": "Train", "Mar": "Sea", "Montaña": "Mountain", "Río": "River",
            "Flor": "Flower", "Árbol": "Tree", "Niño": "Child"
        }
        items = random.sample(list(palabras.items()), total // 2)
        for e, i in items:
            cartas.append({
                "front": validar_texto_carta(e), 
                "back": validar_texto_carta(i), 
                "flipped": False, 
                "matched": False
            })
            cartas.append({
                "front": validar_texto_carta(i), 
                "back": validar_texto_carta(e), 
                "flipped": False, 
                "matched": False
            })

    random.shuffle(cartas)
    return cartas

# ---------------- FUNCIONES DE INTERFAZ ----------------
def draw_text(text, font_size, color, x, y, align="left", font_name=FONT_NAME):
    font = pygame.font.SysFont(font_name, font_size)
    text_surface = font.render(text, True, color)
    text_rect = text_surface.get_rect()
    if align == "center":
        text_rect.center = (x, y)
    elif align == "right":
        text_rect.right = x
        text_rect.top = y
    else:
        text_rect.left = x
        text_rect.top = y
    screen.blit(text_surface, text_rect)
    return text_rect

def draw_button(text, x, y, width, height, color=BUTTON_COLOR, hover_color=BUTTON_HOVER_COLOR, 
                text_color=BUTTON_TEXT_COLOR, border_radius=8, font_size=24):
    mouse_pos = pygame.mouse.get_pos()
    button_rect = pygame.Rect(x, y, width, height)
    # Verificar si el mouse está sobre el botón
    if button_rect.collidepoint(mouse_pos):
        pygame.draw.rect(screen, hover_color, button_rect, border_radius=border_radius)
    else:
        pygame.draw.rect(screen, color, button_rect, border_radius=border_radius)
    # Dibujar texto centrado
    font = pygame.font.SysFont(FONT_NAME, font_size)
    text_surf = font.render(text, True, text_color)
    text_rect = text_surf.get_rect(center=button_rect.center)
    screen.blit(text_surf, text_rect)
    return button_rect

def draw_card(card, x, y, width, height):
    if card["matched"]:
        pygame.draw.rect(screen, CARD_MATCHED_COLOR, (x, y, width, height), border_radius=8)
    elif card["flipped"]:
        pygame.draw.rect(screen, CARD_FLIPPED_COLOR, (x, y, width, height), border_radius=8)
    else:
        pygame.draw.rect(screen, CARD_COLOR, (x, y, width, height), border_radius=8)
        # Dibujar patrón de fondo para cartas no volteadas
        pygame.draw.rect(screen, BLUE, (x, y, width, height), 2, border_radius=8)
        for i in range(0, width, 10):
            pygame.draw.line(screen, LIGHTBLUE, (x + i, y), (x + i, y + height), 1)
        for i in range(0, height, 10):
            pygame.draw.line(screen, LIGHTBLUE, (x, y + i), (x + width, y + i), 1)
    
    # Dibujar contenido de la carta
    if card["flipped"] or card["matched"]:
        font_size = 20 if len(str(card["front"])) < 10 else 16
        font = pygame.font.SysFont(FONT_NAME, font_size)
        text = font.render(str(card["front"]), True, BLACK)
        text_rect = text.get_rect(center=(x + width//2, y + height//2))
        screen.blit(text, text_rect)

def play_sound(sound):
    if sound:
        try:
            sound.play()
        except pygame.error:
            pass

# ---------------- SERVER THREAD CON VALIDACIONES MEJORADAS ----------------
class ServerThread(threading.Thread):
    def __init__(self, host='0.0.0.0', port=5555):
        super().__init__()
        self.host = host
        self.port = port
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # Configurar opciones del socket
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self.server.bind((self.host, self.port))
            self.server.listen(2)
        except Exception as e:
            print(f"Error al iniciar servidor: {e}")
            raise
        self.clients = []
        self.running = True
        self.state = {
            "ready": [False, False], 
            "cartas": [], 
            "turno": 0, 
            "scores": [0, 0], 
            "abandon": -1,
            "nombres": ["Jugador 1", "Jugador 2"],
            "valido": True
        }
        
    def run(self):
        accept_thread = threading.Thread(target=self.accept_clients)
        accept_thread.start()
        while self.running:
            time.sleep(0.1)
            # Enviar estado solo si hay 2 clientes conectados
            if len(self.clients) == 2:
                try:
                    # Validar estado antes de enviar
                    if self.validar_estado():
                        data = pickle.dumps(self.state)
                        for c in self.clients[:]: # Copia de la lista para iterar de forma segura si se remueve un cliente
                            try:
                                c.sendall(data)
                            except (ConnectionError, OSError):
                                # Cliente desconectado
                                self.manejar_cliente_desconectado(c)
                except Exception as e:
                    print(f"Error en servidor (envío de estado): {e}")
                    # No detener el servidor por errores de envío, manejar desconexión en el except del sendall
            # Si no hay clientes, el servidor sigue corriendo esperando nuevas conexiones
            # El cierre definitivo se maneja en close_all o stop()
        print("Cerrando servidor...")
        self.close_all()

    def validar_estado(self):
        """Valida la integridad del estado del juego"""
        try:
            # Validar tipos de datos
            if not isinstance(self.state["ready"], list) or len(self.state["ready"]) != 2:
                return False
            if not isinstance(self.state["scores"], list) or len(self.state["scores"]) != 2:
                return False
            if not isinstance(self.state["nombres"], list) or len(self.state["nombres"]) != 2:
                return False
            if not all(isinstance(score, int) for score in self.state["scores"]):
                return False
            if not all(isinstance(ready, bool) for ready in self.state["ready"]):
                return False
            if not all(isinstance(nombre, str) for nombre in self.state["nombres"]):
                return False
            # Validar cartas
            if not isinstance(self.state["cartas"], list):
                return False
            for carta in self.state["cartas"]:
                if not all(key in carta for key in ["front", "back", "flipped", "matched"]):
                    return False
            return True
        except (KeyError, TypeError):
            return False

    def manejar_cliente_desconectado(self, cliente):
        """Maneja la desconexión de un cliente"""
        try:
            if cliente in self.clients:
                idx = self.clients.index(cliente)
                self.state["abandon"] = idx
                print(f"Cliente {idx} se ha desconectado. Marcando abandono.")
                self.clients.remove(cliente)
                cliente.close()
                # Si solo queda un cliente o ninguno, ya no se enviarán estados en el bucle principal
                # El servidor seguirá aceptando nuevas conexiones o esperando a que se vaya el último cliente
                # Si no hay clientes, el servidor espera nuevas conexiones
        except (ValueError, OSError) as e:
            print(f"Error manejando desconexión de cliente: {e}")

    def accept_clients(self):
        while self.running: # Aceptar clientes indefinidamente mientras el servidor esté corriendo
            try:
                self.server.settimeout(1.0) # Timeout para permitir salir del accept si self.running cambia
                conn, addr = self.server.accept()
                print(f"Cliente {addr} conectándose...")
                conn.settimeout(CONNECTION_TIMEOUT)
                self.clients.append(conn)
                client_thread = threading.Thread(target=self.handle_client, args=(conn, len(self.clients)-1))
                client_thread.start()
                # Si se conectan 2 clientes, dejar de aceptar más
                if len(self.clients) >= 2:
                    print("Número máximo de clientes alcanzado. Dejando de aceptar conexiones.")
                    break
            except socket.timeout:
                continue # Volver a verificar si self.running es True
            except Exception as e:
                if self.running: # Solo imprimir error si no se está deteniendo
                    print(f"Error aceptando cliente: {e}")
                if self.running:
                    time.sleep(0.1)
                continue

    def handle_client(self, conn, idx):
        # Recibir nombre inicial
        try:
            data = conn.recv(8192)
            if not  data:
                print(f"Cliente {idx} envió datos vacíos al conectar.")
                return # Salir si no se recibe nada inicialmente
            # Validar datos recibidos
            try:
                msg = pickle.loads(data)
            except (pickle.UnpicklingError, EOFError, AttributeError):
                print("Nombre recibido no válido")
                return # Salir si el nombre no es válido
            # Procesar nombre
            if "nombre" in msg:
                nombre = validar_nombre(msg["nombre"])
                self.state["nombres"][idx] = nombre
                print(f"Cliente {idx} ({nombre}) conectado.")
            else:
                print(f"Cliente {idx} no envió nombre válido.")
                return # Salir si no se recibió un nombre
        except socket.timeout:
            print(f"Timeout recibiendo nombre del cliente {idx}")
            return # Salir si no se recibe el nombre a tiempo
        except (ConnectionError, OSError) as e:
            print(f"Error recibiendo nombre del cliente {idx}: {e}")
            return # Salir si hay un error de conexión al recibir el nombre

        # Bucle principal para recibir mensajes de juego
        while self.running:
            try:
                data = conn.recv(8192)
                if not  data:
                    print(f"Conexión con cliente {idx} cerrada (datos vacíos).")
                    break # Salir si se recibe data vacía
                # Validar datos recibidos
                try:
                    msg = pickle.loads(data)
                except (pickle.UnpicklingError, EOFError, AttributeError):
                    print("Datos recibidos no válidos")
                    break # Salir si los datos no son válidos
                # Validar y procesar mensaje
                if self.validar_mensaje(msg):
                    if "ready" in msg:
                        self.state["ready"][idx] = bool(msg["ready"])
                        print(f"Cliente {idx} cambió ready a: {self.state['ready'][idx]}")
                    if "flipped" in msg and "cartas" in msg:
                        # Validar cartas recibidas
                        if self.validar_cartas(msg["cartas"]):
                            self.state["cartas"] = msg["cartas"]
                            self.state["turno"] = int(msg["turno"])
                            self.state["scores"] = [int(s) for s in msg["scores"]]
                            print(f"Cliente {idx} actualizó el estado del juego.")
                    # No procesamos más "nombre" aquí, ya se hizo arriba
            except socket.timeout:
                # print(f"Timeout con cliente {idx}") # Comentado para no saturar la consola
                continue # Volver al inicio del bucle para verificar si self.running cambió
            except (ConnectionError, OSError) as e:
                print(f"Cliente {idx} desconectado: {e}")
                break # Salir del bucle si hay error de conexión
            except Exception as e:
                print(f"Error con cliente {idx}: {e}")
                break # Salir del bucle si hay otro error
        # Marcar abandono si el cliente se desconecta o se cierra el servidor
        # No marcar abandono si es el último cliente y se va, porque no hay con quién jugar
        # Solo marcar abandono si había 2 clientes y uno se va
        if len(self.clients) == 2: # Si había 2 clientes y uno se va
             self.state["abandon"] = idx
             print(f"Cliente {idx} abandonó la partida con 2 jugadores. Marcando abandono.")
        # Llamar a manejar_cliente_desconectado para limpiar la conexión
        self.manejar_cliente_desconectado(conn) # Pasar el objeto conn directamente
        # No es necesario self.running = False aquí, eso lo maneja el bucle principal del servidor o stop()


    def validar_mensaje(self, msg):
        """Valida la estructura del mensaje recibido"""
        if not isinstance(msg, dict):
            return False
        # Validar según el tipo de mensaje
        if "ready" in msg:
            if not isinstance(msg["ready"], bool):
                return False
        if "nombre" in msg:
            if not isinstance(msg["nombre"], str) or len(msg["nombre"]) > MAX_NAME_LENGTH:
                return False
        if "flipped" in msg:
            if not all(key in msg for key in ["cartas", "turno", "scores"]):
                return False
        return True

    def validar_cartas(self, cartas):
        """Valida la estructura de las cartas"""
        if not isinstance(cartas, list):
            return False
        for carta in cartas:
            if not isinstance(carta, dict):
                return False
            if not all(key in carta for key in ["front", "back", "flipped", "matched"]):
                return False
            if not all(isinstance(carta[key], bool) for key in ["flipped", "matched"]):
                return False
        return True

    def stop(self):
        self.running = False
        try:
            self.server.close() # Cerrar el socket de escucha para interrumpir accept()
        except OSError:
            pass

    def close_all(self):
        for c in self.clients[:]: # Usar copia de la lista para iterar de forma segura
            try: 
                c.close()
            except OSError: 
                pass
        self.clients.clear() # Limpiar la lista después de cerrar
        try: 
            self.server.close()
        except OSError: 
            pass

# ---------------- CLIENTE PRINCIPAL CON VALIDACIONES MEJORADAS ----------------
class Client:
    def __init__(self):
        self.running = True
        self.state = "inicio"
        self.name = "Jugador"
        self.modo = "País-Capital"
        self.dificultad = "Fácil"
        self.solo = True
        self.input_text = ""
        self.input_active = False
        self.ready = False
        self.other_ready = False
        self.server_thread = None
        self.codigo_sala = ""
        self.cartas = []
        self.flipped = []
        self.turno = 0
        self.scores = [0, 0]
        self.nombres = ["Jugador 1", "Jugador 2"]
        self.highscores = load_highscores()
        self.timer = 0
        self.timer_active = False
        self.game_over = False
        self.winner = -1
        self.editing_name = False
        self.show_modes_dialog = False
        self.show_difficulty_dialog = False
        self.show_records_dialog = False
        self.show_join_dialog = False
        self.connection_error = False
        self.last_connection_attempt = 0
        self.reconnection_delay = 5
        self.es_anfitrion = False
        self.ip_servidor = None
        self.sock = None
        self.client_thread = None

    # ---------------- MÉTODOS DE VALIDACIÓN DEL CLIENTE ----------------
    def validar_estado_juego(self):
        """Valida que el estado del juego sea coherente"""
        if not self.cartas:
            return False
        # Verificar que todas las cartas tienen la estructura correcta
        for carta in self.cartas:
            if not all(key in carta for key in ["front", "back", "flipped", "matched"]):
                return False
        # Verificar que los scores son números válidos
        if not all(isinstance(score, int) and score >= 0 for score in self.scores):
            return False
        return True

    def puede_voltear_carta(self, index):
        """Determina si se puede voltear una carta específica"""
        if not self.validar_estado_juego():
            return False
        if index < 0 or index >= len(self.cartas):
            return False
        if self.game_over:
            return False
        if not self.solo and self.turno != (0 if self.es_anfitrion else 1):
            return False
        carta = self.cartas[index]
        if carta["flipped"] or carta["matched"]:
            return False
        if len(self.flipped) >= 2:
            return False
        return True

    def validar_transicion_estado(self, nuevo_estado):
        """Valida si es posible cambiar al nuevo estado"""
        estados_validos = {
            "inicio": ["sala", "juego"],
            "sala": ["inicio", "juego"],
            "juego": ["inicio", "game_over"],
            "game_over": ["inicio"]
        }
        return nuevo_estado in estados_validos.get(self.state, [])

    # ---------------- MÉTODOS MODIFICADOS CON VALIDACIONES ----------------
    def connect_to_server(self, host, port):
        """Conecta al servidor con validaciones y manejo de errores"""
        current_time = time.time()
        if current_time - self.last_connection_attempt < self.reconnection_delay:
            return False
        self.last_connection_attempt = current_time
        try:
            # Validar parámetros de conexión
            if not host or not isinstance(port, int) or port <= 0:
                raise ValueError("Parámetros de conexión inválidos")
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(CONNECTION_TIMEOUT)
            self.sock.connect((host, port))
            self.sock.settimeout(None)
            self.client_thread = threading.Thread(target=self.receive_server)
            self.client_thread.daemon = True
            self.client_thread.start()
            # Enviar nombre validado al servidor
            nombre_validado = validar_nombre(self.name)
            self.send_to_server({"nombre": nombre_validado})
            self.connection_error = False
            return True
        except socket.timeout:
            self.connection_error = True
            self.alerta("Timeout de conexión. El servidor no respondió.")
            return False
        except ConnectionRefusedError:
            self.connection_error = True
            self.alerta("No se pudo conectar al servidor. Verifica el código de sala.")
            return False
        except Exception as e:
            self.connection_error = True
            self.alerta(f"Error de conexión: {str(e)}")
            return False

    def receive_server(self):
        """Recibe datos del servidor con validación"""
        while self.running and not self.connection_error:
            try:
                data = self.sock.recv(8192)
                if not  data:
                    self.connection_error = True
                    print("Servidor cerró la conexión (datos vacíos).")
                    break
                # Validar datos recibidos
                try:
                    state_server = pickle.loads(data)
                except (pickle.UnpicklingError, EOFError, AttributeError):
                    print("Datos recibidos no válidos")
                    self.connection_error = True
                    break
                # Validar estructura del estado recibido
                if not self.validar_estado_recibido(state_server):
                    print("Estado recibido no válido")
                    continue
                # Actualizar estado local
                self.actualizar_estado_desde_servidor(state_server)
            except socket.timeout:
                self.connection_error = True
                self.alerta("Conexión perdida con el servidor (timeout).")
                break
            except ConnectionResetError:
                self.connection_error = True
                self.alerta("Conexión con el servidor fue reiniciada.")
                break
            except Exception as e:
                print(f"Error recibiendo datos: {e}")
                self.connection_error = True
                break
        if self.connection_error and self.state != "inicio":
            self.alerta("Error de conexión. Volviendo al menú principal.")
            self.state = "inicio"

    def validar_estado_recibido(self, estado):
        """Valida la estructura del estado recibido del servidor"""
        try:
            if not isinstance(estado, dict):
                return False
            # Validar campos obligatorios
            campos_obligatorios = ["ready", "cartas", "turno", "scores", "nombres", "abandon"]
            if not all(campo in estado for campo in campos_obligatorios):
                return False
            # Validar tipos de datos
            if not isinstance(estado["ready"], list) or len(estado["ready"]) != 2:
                return False
            if not isinstance(estado["scores"], list) or len(estado["scores"]) != 2:
                return False
            if not isinstance(estado["nombres"], list) or len(estado["nombres"]) != 2:
                return False
            if not isinstance(estado["cartas"], list):
                return False
            # Validar cartas individualmente
            for carta in estado["cartas"]:
                if not all(key in carta for key in ["front", "back", "flipped", "matched"]):
                    return False
            return True
        except (KeyError, TypeError):
            return False

    def actualizar_estado_desde_servidor(self, estado_servidor):
        """Actualiza el estado local desde el servidor con validación"""
        try:
            # Validar y procesar cartas
            if self.validar_cartas(estado_servidor["cartas"]):
                self.cartas = estado_servidor["cartas"]
            # Validar y procesar otros campos
            if all(isinstance(ready, bool) for ready in estado_servidor["ready"]):
                # Actualizar estado de readiness
                if self.es_anfitrion:
                    self.ready = estado_servidor["ready"][0]
                    self.other_ready = estado_servidor["ready"][1]
                else:
                    self.ready = estado_servidor["ready"][1]
                    self.other_ready = estado_servidor["ready"][0]
            if isinstance(estado_servidor["turno"], int) and 0 <= estado_servidor["turno"] <= 1:
                # Ajustar turno según si somos anfitrión o invitado
                if self.es_anfitrion:
                    self.turno = estado_servidor["turno"]
                else:
                    self.turno = 1 - estado_servidor["turno"]
            if all(isinstance(score, int) for score in estado_servidor["scores"]):
                self.scores = estado_servidor["scores"]
            if all(isinstance(nombre, str) for nombre in estado_servidor["nombres"]):
                self.nombres = estado_servidor["nombres"]
            if estado_servidor["abandon"] != -1:
                abandon = estado_servidor["abandon"]
                if abandon == 0:
                    self.alerta("El anfitrión abandonó la partida")
                else:
                    self.alerta("El invitado abandonó la partida")
                self.state = "inicio"
        except Exception as e:
            print(f"Error actualizando estado: {e}")

    def validar_cartas(self, cartas):
        """Valida la estructura de las cartas"""
        if not isinstance(cartas, list):
            return False
        for carta in cartas:
            if not isinstance(carta, dict):
                return False
            if not all(key in carta for key in ["front", "back", "flipped", "matched"]):
                return False
        return True

    def send_to_server(self, msg):
        """Envía mensajes al servidor con validación"""
        if not hasattr(self, 'sock') or self.connection_error:
            return False
        try:
            # Validar mensaje antes de enviar
            if not self.validar_mensaje_cliente(msg):
                return False
            data = pickle.dumps(msg)
            self.sock.sendall(data)
            return True
        except Exception as e:
            print(f"Error enviando datos: {e}")
            self.connection_error = True
            return False

    def validar_mensaje_cliente(self, msg):
        """Valida mensajes antes de enviar al servidor"""
        if not isinstance(msg, dict):
            return False
        if "ready" in msg and not isinstance(msg["ready"], bool):
            return False
        if "nombre" in msg and (not isinstance(msg["nombre"], str) or len(msg["nombre"]) > MAX_NAME_LENGTH):
            return False
        if "flipped" in msg:
            if not all(key in msg for key in ["cartas", "turno", "scores"]):
                return False
            if not self.validar_cartas(msg["cartas"]):
                return False
        return True

    def crear_sala(self):
        """Crea una sala como anfitrión"""
        if not self.validar_transicion_estado("sala"):
            return
        # Validar que tenga un nombre
        if not self.name or self.name.strip() == "":
            self.alerta("Debes ingresar un nombre antes de crear una sala")
            return
        self.state = "sala"
        # OBTENER IP REAL Y GENERAR CÓDIGO - CORRECCIÓN IMPORTANTE
        ip_anfitrion = obtener_ip_local()
        self.codigo_sala = ip_a_codigo(ip_anfitrion)
        self.ready = False
        self.other_ready = False
        self.es_anfitrion = True
        self.ip_servidor = ip_anfitrion  # Usar la IP real, no localhost
        # Iniciar servidor automáticamente al crear sala
        try:
            self.server_thread = ServerThread(host='0.0.0.0', port=5555)
            self.server_thread.state["cartas"] = generar_cartas(self.modo, self.dificultad)
            self.server_thread.state["nombres"][0] = self.name
            self.server_thread.start()
            # Pequeña pausa para que el servidor se inicie
            time.sleep(0.5)
            # Conectar cliente al servidor local
            if not self.connect_to_server("127.0.0.1", 5555):
                self.state = "inicio"
                if self.server_thread:
                    self.server_thread.stop()
        except Exception as e:
            self.alerta(f"Error al crear sala: {str(e)}")
            self.state = "inicio"

    def unirse_sala_con_codigo(self, codigo):
        """Une a una sala con validación de código"""
        # Validar que tenga un nombre
        if not self.name or self.name.strip() == "":
            self.alerta("Debes ingresar un nombre antes de unirte a una sala")
            return
        # Validar código
        if not codigo or not isinstance(codigo, str) or len(codigo) != 5:
            self.alerta("Código de sala inválido. Debe tener 5 caracteres.")
            return
        # Validar que el código solo contenga caracteres permitidos
        if not all(c in string.ascii_uppercase + string.digits for c in codigo):
            self.alerta("Código de sala inválido. Solo use letras mayúsculas y números.")
            return
        
        self.codigo_sala = codigo
        self.es_anfitrion = False
        # CONVERTIR CÓDIGO A IP REAL
        ip_anfitrion = codigo_a_ip(codigo)
        self.ip_servidor = ip_anfitrion
        # Intentar conexión
        if self.connect_to_server(ip_anfitrion, 5555):
            self.ready = False
            self.other_ready = False
            self.state = "sala"
        else:
            self.state = "inicio"

    def dar_listo(self):
        """Marca al jugador como listo para comenzar"""
        if not hasattr(self, 'sock') or self.connection_error:
            self.alerta("Error de conexión. No se puede cambiar el estado.")
            return
        self.ready = not self.ready
        if not self.send_to_server({"ready": self.ready}):
            self.ready = not self.ready
            self.alerta("Error al enviar estado al servidor")

    def start_game(self):
        """Inicia el juego con validaciones"""
        if not self.validar_transicion_estado("juego"):
            return
        # En modo multijugador, solo el anfitrión puede iniciar el juego
        if not self.solo and not self.es_anfitrion:
            return
        self.state = "juego"
        self.timer = 0
        self.timer_active = True
        self.game_over = False
        self.winner = -1
        if self.solo:
            # Validar modo y dificultad antes de generar cartas
            modo_valido = validar_modo(self.modo)
            dificultad_valida = validar_dificultad(self.dificultad)
            self.cartas = generar_cartas(modo_valido, dificultad_valida)
            self.turno = 0
            self.scores = [0, 0]
            self.flipped = []

    def click_juego(self, pos):
        """Maneja clicks en el juego con validaciones"""
        if not self.validar_estado_juego():
            return
        if self.game_over:
            return
        # En multijugador, solo puede jugar cuando es su turno
        if not self.solo and self.turno != (0 if self.es_anfitrion else 1):
            return
        cols = 3 if self.dificultad == "Fácil" else 4 if self.dificultad == "Medio" else 5
        size = min(WIDTH // cols, (HEIGHT - 100) // cols)
        mx, my = pos
        for i, card in enumerate(self.cartas):
            cx = (i % cols) * size
            cy = (i // cols) * size + 100
            if cx <= mx <= cx + size and cy <= my <= cy + size:
                if self.puede_voltear_carta(i):
                    card["flipped"] = True
                    self.flipped.append(i)
                    if flip_sound:
                        flip_sound.play()
                    # Enviar estado al servidor en modo multijugador
                    if not self.solo:
                        self.send_to_server({
                            "flipped": True,
                            "cartas": self.cartas,
                            "turno": self.turno,
                            "scores": self.scores
                        })
                    break

    def update(self):
        """Actualiza el estado del juego con validaciones"""
        if self.state == "juego" and not self.game_over and self.validar_estado_juego():
            # Verificar si hay dos cartas volteadas
            if len(self.flipped) == 2:
                a, b = self.flipped
                # Validar índices
                if a < 0 or a >= len(self.cartas) or b < 0 or b >= len(self.cartas):
                    self.flipped = []
                    return
                # Las cartas coinciden
                if self.cartas[a]["back"] == self.cartas[b]["front"] or self.cartas[a]["front"] == self.cartas[b]["back"]:
                    self.cartas[a]["matched"] = True
                    self.cartas[b]["matched"] = True
                    self.scores[self.turno] += 1
                    if match_sound:
                        match_sound.play()
                    # Verificar si el juego ha terminado
                    all_matched = all(card["matched"] for card in self.cartas)
                    if all_matched:
                        self.game_over = True
                        if self.solo:
                            new_highscore = save_highscore(self.modo, self.scores[0])
                            if new_highscore and win_sound:
                                win_sound.play()
                        elif win_sound:
                            win_sound.play()
                        # Determinar ganador en modo multijugador
                        if not self.solo:
                            if self.scores[0] > self.scores[1]:
                                self.winner = 0 if self.es_anfitrion else 1
                            elif self.scores[1] > self.scores[0]:
                                self.winner = 1 if self.es_anfitrion else 0
                            else:
                                self.winner = 2
                else:
                    # Las cartas no coinciden
                    pygame.time.delay(800)
                    self.cartas[a]["flipped"] = False
                    self.cartas[b]["flipped"] = False
                    # Cambiar turno en modo multijugador
                    if not self.solo:
                        self.turno = 1 - self.turno
                self.flipped = []
                # Enviar estado actualizado al servidor
                if not self.solo:
                    self.send_to_server({
                        "flipped": True,
                        "cartas": self.cartas,
                        "turno": self.turno,
                        "scores": self.scores
                    })

    def abandonar(self):
        """Abandona la sala con confirmación"""
        if not self.validar_transicion_estado("inicio"):
            return
        confirm = self.confirm_dialog("¿Seguro que desea abandonar la sala?")
        if confirm:
            self.state = "inicio"
            if not self.solo:
                try: 
                    self.send_to_server({"abandon": True})
                except: 
                    pass
                try: 
                    if hasattr(self, 'sock'):
                        self.sock.close()
                except: 
                    pass
                if self.server_thread:
                    self.server_thread.stop()

    def confirmar_salida(self):
        """Confirma salida del juego"""
        if not self.validar_transicion_estado("inicio"):
            return
        confirm = self.confirm_dialog("¿Seguro que desea salir del juego?")
        if confirm:
            self.state = "inicio"
            if not self.solo:
                try: 
                    self.send_to_server({"abandon": True})
                except: 
                    pass
            self.timer_active = False

    def handle_click(self, pos):
        """Maneja clicks con validación de estado"""
        try:
            x, y = pos
            if not (0 <= x <= WIDTH and 0 <= y <= HEIGHT):
                return
            if self.state == "inicio":
                if self.show_modes_dialog:
                    self.handle_modes_dialog_click(pos)
                    return
                elif self.show_difficulty_dialog:
                    self.handle_difficulty_dialog_click(pos)
                    return
                elif self.show_records_dialog:
                    self.handle_records_dialog_click(pos)
                    return
                elif self.show_join_dialog:
                    return
                # Botones principales
                btn_name = draw_button("Nombre: " + self.name, WIDTH//2 - 150, 150, 300, 50, 
                                      BUTTON_ALT_COLOR, BUTTON_ALT_HOVER, font_size=26)
                if btn_name.collidepoint(pos):
                    self.editing_name = True
                    self.input_text = self.name
                    if click_sound:
                        click_sound.play()
                btn_modo = draw_button("Modo: " + self.modo, WIDTH//2 - 150, 220, 300, 50, 
                                      BUTTON_ALT_COLOR, BUTTON_ALT_HOVER, font_size=26)
                if btn_modo.collidepoint(pos):
                    self.show_modes_dialog = True
                    if click_sound:
                        click_sound.play()
                btn_dificultad = draw_button("Dificultad: " + self.dificultad, WIDTH//2 - 150, 290, 300, 50, 
                                            BUTTON_ALT_COLOR, BUTTON_ALT_HOVER, font_size=26)
                if btn_dificultad.collidepoint(pos):
                    self.show_difficulty_dialog = True
                    if click_sound:
                        click_sound.play()
                btn_solo = draw_button("Jugar Solo", WIDTH//2 - 150, 360, 300, 50, font_size=26)
                if btn_solo.collidepoint(pos):
                    self.solo = True
                    self.start_game()
                    if click_sound:
                        click_sound.play()
                btn_crear = draw_button("Crear Sala", WIDTH//2 - 150, 430, 300, 50, font_size=26)
                if btn_crear.collidepoint(pos):
                    self.solo = False
                    self.crear_sala()
                    if click_sound:
                        click_sound.play()
                btn_unirse = draw_button("Unirse a Sala", WIDTH//2 - 150, 500, 300, 50, font_size=26)
                if btn_unirse.collidepoint(pos):
                    self.solo = False
                    self.show_join_dialog = True
                    self.input_text = ""
                    if click_sound:
                        click_sound.play()
                btn_records = draw_button("Ver Records", WIDTH//2 - 150, 570, 300, 50, 
                                         PURPLE, (200, 100, 255), font_size=26)
                if btn_records.collidepoint(pos):
                    self.show_records_dialog = True
                    if click_sound:
                        click_sound.play()
            elif self.state == "sala":
                # Botón de listo
                btn_listo = pygame.Rect(WIDTH//2 - 100, 400, 200, 40)
                if btn_listo.collidepoint(pos):
                    self.dar_listo()
                    if click_sound:
                        click_sound.play()
                # Botón de iniciar juego (solo para anfitrión cuando ambos estén listos)
                if self.es_anfitrion and self.ready and self.other_ready:
                    btn_iniciar = pygame.Rect(WIDTH//2 - 100, 470, 200, 40)
                    if btn_iniciar.collidepoint(pos):
                        self.start_game()
                        if click_sound:
                            click_sound.play()
                # Botón de salir
                btn_salir = pygame.Rect(WIDTH//2 - 100, 540, 200, 40)
                if btn_salir.collidepoint(pos):
                    self.abandonar()
                    if click_sound:
                        click_sound.play()
            elif self.state == "juego":
                # Botón de salir
                btn_salir = pygame.Rect(50, HEIGHT-50, 150, 40)
                if btn_salir.collidepoint(pos):
                    self.confirmar_salida()
                    if click_sound:
                        click_sound.play()
                else:
                    self.click_juego(pos)
        except Exception as e:
            print(f"Error manejando click: {e}")

    def handle_modes_dialog_click(self, pos):
        x, y = pos
        # Botones de modos dentro del diálogo
        btn_pais = pygame.Rect(WIDTH//2 - 150, HEIGHT//2 - 100, 300, 50)
        if btn_pais.collidepoint(pos):
            self.modo = "País-Capital"
            self.show_modes_dialog = False
            if click_sound:
                click_sound.play()
        btn_mate = pygame.Rect(WIDTH//2 - 150, HEIGHT//2 - 30, 300, 50)
        if btn_mate.collidepoint(pos):
            self.modo = "Matemáticas"
            self.show_modes_dialog = False
            if click_sound:
                click_sound.play()
        btn_idioma = pygame.Rect(WIDTH//2 - 150, HEIGHT//2 + 40, 300, 50)
        if btn_idioma.collidepoint(pos):
            self.modo = "Español-Inglés"
            self.show_modes_dialog = False
            if click_sound:
                click_sound.play()
        # Botón de cerrar
        btn_cerrar = pygame.Rect(WIDTH//2 - 50, HEIGHT//2 + 110, 100, 40)
        if btn_cerrar.collidepoint(pos):
            self.show_modes_dialog = False
            if click_sound:
                click_sound.play()

    def handle_difficulty_dialog_click(self, pos):
        x, y = pos
        # Botones de dificultad dentro del diálogo
        btn_facil = pygame.Rect(WIDTH//2 - 150, HEIGHT//2 - 100, 300, 50)
        if btn_facil.collidepoint(pos):
            self.dificultad = "Fácil"
            self.show_difficulty_dialog = False
            if click_sound:
                click_sound.play()
        btn_medio = pygame.Rect(WIDTH//2 - 150, HEIGHT//2 - 30, 300, 50)
        if btn_medio.collidepoint(pos):
            self.dificultad = "Medio"
            self.show_difficulty_dialog = False
            if click_sound:
                click_sound.play()
        btn_dificil = pygame.Rect(WIDTH//2 - 150, HEIGHT//2 + 40, 300, 50)
        if btn_dificil.collidepoint(pos):
            self.dificultad = "Difícil"
            self.show_difficulty_dialog = False
            if click_sound:
                click_sound.play()
        # Botón de cerrar
        btn_cerrar = pygame.Rect(WIDTH//2 - 50, HEIGHT//2 + 110, 100, 40)
        if btn_cerrar.collidepoint(pos):
            self.show_difficulty_dialog = False
            if click_sound:
                click_sound.play()

    def handle_records_dialog_click(self, pos):
        x, y = pos
        # Botón de cerrar
        btn_cerrar = pygame.Rect(WIDTH//2 - 50, HEIGHT//2 + 140, 100, 40)
        if btn_cerrar.collidepoint(pos):
            self.show_records_dialog = False
            if click_sound:
                click_sound.play()

    def draw(self):
        screen.fill(SCREEN_BG)
        if self.state == "inicio":
            self.draw_inicio()
        elif self.state == "sala":
            self.draw_sala()
        elif self.state == "juego":
            self.draw_juego()
        pygame.display.flip()

    def draw_inicio(self):
        # Título
        draw_text("JUEGO DE MEMORIA EDUCATIVO", 48, BLUE, WIDTH//2, 50, "center", "Arial Black")
        draw_text("1 VS 1", 36, PURPLE, WIDTH//2, 100, "center", "Arial")
        # Botones principales centrados
        draw_button("Nombre: " + self.name, WIDTH//2 - 150, 150, 300, 50, 
                   BUTTON_ALT_COLOR, BUTTON_ALT_HOVER, font_size=26)
        draw_button("Modo: " + self.modo, WIDTH//2 - 150, 220, 300, 50, 
                   BUTTON_ALT_COLOR, BUTTON_ALT_HOVER, font_size=26)
        draw_button("Dificultad: " + self.dificultad, WIDTH//2 - 150, 290, 300, 50, 
                   BUTTON_ALT_COLOR, BUTTON_ALT_HOVER, font_size=26)
        draw_button("Jugar Solo", WIDTH//2 - 150, 360, 300, 50, font_size=26)
        draw_button("Crear Sala", WIDTH//2 - 150, 430, 300, 50, font_size=26)
        draw_button("Unirse a Sala", WIDTH//2 - 150, 500, 300, 50, font_size=26)
        draw_button("Ver Records", WIDTH//2 - 150, 570, 300, 50, 
                   PURPLE, (200, 100, 255), font_size=26)
        # Diálogos modales
        if self.show_modes_dialog:
            self.draw_modes_dialog()
        if self.show_difficulty_dialog:
            self.draw_difficulty_dialog()
        if self.show_records_dialog:
            self.draw_records_dialog()
        if self.show_join_dialog:
            self.draw_join_dialog()
        if self.editing_name:
            self.draw_name_dialog()

    def draw_modes_dialog(self):
        # Fondo semi-transparente
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 128))
        screen.blit(overlay, (0, 0))
        # Diálogo
        dialog_rect = pygame.Rect(WIDTH//2 - 200, HEIGHT//2 - 150, 400, 300)
        pygame.draw.rect(screen, DIALOG_BG, dialog_rect, border_radius=10)
        pygame.draw.rect(screen, BLUE, dialog_rect, 3, border_radius=10)
        # Título
        draw_text("SELECCIONAR MODO", 32, BLUE, WIDTH//2, HEIGHT//2 - 120, "center")
        # Botones de modos
        draw_button("País-Capital", WIDTH//2 - 150, HEIGHT//2 - 100, 300, 50, 
                   GREEN if self.modo == "País-Capital" else BUTTON_ALT_COLOR,
                   GREEN if self.modo == "País-Capital" else BUTTON_ALT_HOVER)
        draw_button("Matemáticas", WIDTH//2 - 150, HEIGHT//2 - 30, 300, 50,
                   GREEN if self.modo == "Matemáticas" else BUTTON_ALT_COLOR,
                   GREEN if self.modo == "Matemáticas" else BUTTON_ALT_HOVER)
        draw_button("Español-Inglés", WIDTH//2 - 150, HEIGHT//2 + 40, 300, 50,
                   GREEN if self.modo == "Español-Inglés" else BUTTON_ALT_COLOR,
                   GREEN if self.modo == "Español-Inglés" else BUTTON_ALT_HOVER)
        # Botón de cerrar
        draw_button("Cerrar", WIDTH//2 - 50, HEIGHT//2 + 110, 100, 40, RED)

    def draw_difficulty_dialog(self):
        # Fondo semi-transparente
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 128))
        screen.blit(overlay, (0, 0))
        # Diálogo
        dialog_rect = pygame.Rect(WIDTH//2 - 200, HEIGHT//2 - 150, 400, 300)
        pygame.draw.rect(screen, DIALOG_BG, dialog_rect, border_radius=10)
        pygame.draw.rect(screen, BLUE, dialog_rect, 3, border_radius=10)
        # Título
        draw_text("SELECCIONAR DIFICULTAD", 32, BLUE, WIDTH//2, HEIGHT//2 - 120, "center")
        # Botones de dificultad
        draw_button("Fácil", WIDTH//2 - 150, HEIGHT//2 - 100, 300, 50,
                   GREEN if self.dificultad == "Fácil" else BUTTON_ALT_COLOR,
                   GREEN if self.dificultad == "Fácil" else BUTTON_ALT_HOVER)
        draw_button("Medio", WIDTH//2 - 150, HEIGHT//2 - 30, 300, 50,
                   GREEN if self.dificultad == "Medio" else BUTTON_ALT_COLOR,
                   GREEN if self.dificultad == "Medio" else BUTTON_ALT_HOVER)
        draw_button("Difícil", WIDTH//2 - 150, HEIGHT//2 + 40, 300, 50,
                   GREEN if self.dificultad == "Difícil" else BUTTON_ALT_COLOR,
                   GREEN if self.dificultad == "Difícil" else BUTTON_ALT_HOVER)
        # Botón de cerrar
        draw_button("Cerrar", WIDTH//2 - 50, HEIGHT//2 + 110, 100, 40, RED)

    def draw_records_dialog(self):
        # Fondo semi-transparente
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 128))
        screen.blit(overlay, (0, 0))
        # Diálogo
        dialog_rect = pygame.Rect(WIDTH//2 - 200, HEIGHT//2 - 150, 400, 350)
        pygame.draw.rect(screen, DIALOG_BG, dialog_rect, border_radius=10)
        pygame.draw.rect(screen, PURPLE, dialog_rect, 3, border_radius=10)
        # Título
        draw_text("RÉCORDS", 36, PURPLE, WIDTH//2, HEIGHT//2 - 120, "center", "Arial Black")
        # Records
        draw_text(f"País-Capital: {self.highscores.get('País-Capital', 0)}", 28, BLACK, WIDTH//2, HEIGHT//2 - 60, "center")
        draw_text(f"Matemáticas: {self.highscores.get('Matemáticas', 0)}", 28, BLACK, WIDTH//2, HEIGHT//2 - 20, "center")
        draw_text(f"Español-Inglés: {self.highscores.get('Español-Inglés', 0)}", 28, BLACK, WIDTH//2, HEIGHT//2 + 20, "center")
        # Instrucción
        draw_text("Puntuaciones más altas en modo individual", 20, GRAY, WIDTH//2, HEIGHT//2 + 70, "center")
        # Botón de cerrar
        draw_button("Cerrar", WIDTH//2 - 50, HEIGHT//2 + 140, 100, 40, RED)

    def draw_join_dialog(self):
        # Fondo semi-transparente
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 128))
        screen.blit(overlay, (0, 0))
        # Diálogo
        dialog_rect = pygame.Rect(WIDTH//2 - 200, HEIGHT//2 - 100, 400, 200)
        pygame.draw.rect(screen, DIALOG_BG, dialog_rect, border_radius=10)
        pygame.draw.rect(screen, BLUE, dialog_rect, 3, border_radius=10)
        # Título
        draw_text("UNIRSE A SALA", 32, BLUE, WIDTH//2, HEIGHT//2 - 70, "center")
        draw_text("Ingresa el código de la sala:", 24, BLACK, WIDTH//2, HEIGHT//2 - 30, "center")
        # Campo de entrada
        input_rect = pygame.Rect(WIDTH//2 - 100, HEIGHT//2, 200, 40)
        pygame.draw.rect(screen, WHITE, input_rect, border_radius=5)
        pygame.draw.rect(screen, BLUE, input_rect, 2, border_radius=5)
        draw_text(self.input_text, 28, BLACK, WIDTH//2, HEIGHT//2 + 5, "center")
        # Instrucciones
        draw_text("Presiona ENTER para unirse", 18, GRAY, WIDTH//2, HEIGHT//2 + 50, "center")
        draw_text("ESC para cancelar", 18, GRAY, WIDTH//2, HEIGHT//2 + 75, "center")

    def draw_name_dialog(self):
        # Fondo semi-transparente
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 128))
        screen.blit(overlay, (0, 0))
        # Diálogo
        dialog_rect = pygame.Rect(WIDTH//2 - 200, HEIGHT//2 - 100, 400, 200)
        pygame.draw.rect(screen, DIALOG_BG, dialog_rect, border_radius=10)
        pygame.draw.rect(screen, BLUE, dialog_rect, 3, border_radius=10)
        # Título
        draw_text("NOMBRE DE JUGADOR", 32, BLUE, WIDTH//2, HEIGHT//2 - 70, "center")
        # Campo de entrada
        input_rect = pygame.Rect(WIDTH//2 - 150, HEIGHT//2 - 20, 300, 40)
        pygame.draw.rect(screen, WHITE, input_rect, border_radius=5)
        pygame.draw.rect(screen, BLUE, input_rect, 2, border_radius=5)
        draw_text(self.input_text, 28, BLACK, WIDTH//2, HEIGHT//2 - 15, "center")
        # Instrucciones
        draw_text("Presiona ENTER para confirmar", 18, GRAY, WIDTH//2, HEIGHT//2 + 30, "center")
        draw_text("ESC para cancelar", 18, GRAY, WIDTH//2, HEIGHT//2 + 55, "center")

    def draw_sala(self):
        draw_text("SALA DE JUEGO", 40, BLUE, WIDTH//2, 50, "center", "Arial Black")
        draw_text(f"Código de Sala: {self.codigo_sala}", 32, BLACK, WIDTH//2, 100, "center")
        # Información de la sala
        draw_text(f"Jugador: {self.name}", 28, BLACK, WIDTH//2, 160, "center")
        draw_text(f"Modo: {self.modo}", 28, BLACK, WIDTH//2, 200, "center")
        draw_text(f"Dificultad: {self.dificultad}", 28, BLACK, WIDTH//2, 240, "center")
        # Estado de los jugadores
        if self.es_anfitrion:
            draw_text("Tú (Anfitrión): " + ("Listo" if self.ready else "No listo"), 
                     28, GREEN if self.ready else RED, WIDTH//2, 300, "center")
            draw_text("Invitado: " + ("Listo" if self.other_ready else "Esperando..."), 
                     28, GREEN if self.other_ready else RED, WIDTH//2, 340, "center")
        else:
            draw_text("Anfitrión: " + ("Listo" if self.other_ready else "Esperando..."), 
                     28, GREEN if self.other_ready else RED, WIDTH//2, 300, "center")
            draw_text("Tú (Invitado): " + ("Listo" if self.ready else "No listo"), 
                     28, GREEN if self.ready else RED, WIDTH//2, 340, "center")
        # Botones centrados - Solo el anfitrión puede iniciar el juego
        draw_button("Dar Listo", WIDTH//2 - 100, 400, 200, 40)
        # Solo mostrar botón de iniciar juego si es anfitrión y ambos están listos
        if self.es_anfitrion and self.ready and self.other_ready:
            draw_button("Iniciar Juego", WIDTH//2 - 100, 470, 200, 40, GREEN)
        else:
            # Botón deshabilitado para invitados o si no están listos
            draw_button("Iniciar Juego", WIDTH//2 - 100, 470, 200, 40, GRAY)
        draw_button("Salir", WIDTH//2 - 100, 540, 200, 40, RED)

    def draw_juego(self):
        # Información de la partida
        draw_text(f"Modo: {self.modo} - {self.dificultad}", 24, BLACK, 20, 20)
        if self.solo:
            draw_text(f"Puntos: {self.scores[0]}", 24, BLACK, WIDTH//2, 20, "center")
            draw_text(f"Tiempo: {int(self.timer)}s", 24, BLACK, WIDTH-20, 20, "right")
        else:
            if self.es_anfitrion:
                draw_text(f"Tú: {self.scores[0]}", 24, BLUE if self.turno == 0 else BLACK, 20, 20)
                draw_text(f"Invitado: {self.scores[1]}", 24, BLUE if self.turno == 1 else BLACK, WIDTH-20, 20, "right")
            else:
                draw_text(f"Anfitrión: {self.scores[0]}", 24, BLUE if self.turno == 1 else BLACK, 20, 20)
                draw_text(f"Tú: {self.scores[1]}", 24, BLUE if self.turno == 0 else BLACK, WIDTH-20, 20, "right")
            if self.es_anfitrion:
                draw_text(f"Turno: {'Tú' if self.turno == 0 else 'Invitado'}", 24, BLUE, WIDTH//2, 20, "center")
            else:
                draw_text(f"Turno: {'Anfitrión' if self.turno == 1 else 'Tú'}", 24, BLUE, WIDTH//2, 20, "center")
        # Dibujar cartas
        cols = 3 if self.dificultad == "Fácil" else 4 if self.dificultad == "Medio" else 5
        size = min(WIDTH // cols, (HEIGHT - 100) // cols)
        for i, card in enumerate(self.cartas):
            cx = (i % cols) * size
            cy = (i // cols) * size + 100
            draw_card(card, cx, cy, size - 5, size - 5)
        # Botón de salir
        draw_button("Salir", 50, HEIGHT-50, 150, 40, color=RED)
        # Mensaje de juego terminado
        if self.game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 128))
            screen.blit(overlay, (0, 0))
            if self.solo:
                draw_text("¡Juego Terminado!", 48, YELLOW, WIDTH//2, HEIGHT//2 - 50, "center")
                draw_text(f"Puntos: {self.scores[0]}", 36, WHITE, WIDTH//2, HEIGHT//2, "center")
                draw_text(f"Tiempo: {int(self.timer)} segundos", 36, WHITE, WIDTH//2, HEIGHT//2 + 40, "center")
                if save_highscore(self.modo, self.scores[0]):
                    draw_text("¡Nuevo Récord!", 36, YELLOW, WIDTH//2, HEIGHT//2 + 80, "center")
                draw_button("Volver al Menú", WIDTH//2 - 100, HEIGHT//2 + 130, 200, 40)
            else:
                draw_text("¡Juego Terminado!", 48, YELLOW, WIDTH//2, HEIGHT//2 - 50, "center")
                if self.winner == 0:
                    draw_text(f"¡{'Tú' if self.es_anfitrion else 'Anfitrión'} Ganas!", 36, WHITE, WIDTH//2, HEIGHT//2, "center")
                elif self.winner == 1:
                    draw_text(f"¡{'Invitado' if self.es_anfitrion else 'Tú'} Ganas!", 36, WHITE, WIDTH//2, HEIGHT//2, "center")
                else:
                    draw_text("¡Empate!", 36, WHITE, WIDTH//2, HEIGHT//2, "center")
                draw_text(f"{self.scores[0]} - {self.scores[1]}", 36, WHITE, WIDTH//2, HEIGHT//2 + 40, "center")
                draw_button("Volver al Menú", WIDTH//2 - 100, HEIGHT//2 + 100, 200, 40)

    def alerta(self, mensaje):
        # Dibujar overlay semi-transparente
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 128))
        screen.blit(overlay, (0, 0))
        # Dibujar cuadro de alerta
        alert_rect = pygame.Rect(WIDTH//2 - 200, HEIGHT//2 - 50, 400, 100)
        pygame.draw.rect(screen, WHITE, alert_rect, border_radius=10)
        pygame.draw.rect(screen, RED, alert_rect, 3, border_radius=10)
        # Dibujar texto
        draw_text(mensaje, 28, BLACK, WIDTH//2, HEIGHT//2 - 15, "center")
        draw_text("Clic para continuar", 20, GRAY, WIDTH//2, HEIGHT//2 + 15, "center")
        pygame.display.flip()
        # Esperar a que el usuario haga clic
        waiting = True
        while waiting:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    waiting = False
                    self.running = False
                if event.type == pygame.MOUSEBUTTONDOWN:
                    waiting = False

    def confirm_dialog(self, mensaje):
        # Dibujar overlay semi-transparente
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 128))
        screen.blit(overlay, (0, 0))
        # Dibujar cuadro de diálogo
        dialog_rect = pygame.Rect(WIDTH//2 - 200, HEIGHT//2 - 75, 400, 150)
        pygame.draw.rect(screen, WHITE, dialog_rect, border_radius=10)
        pygame.draw.rect(screen, BLUE, dialog_rect, 3, border_radius=10)
        # Dibujar texto
        draw_text(mensaje, 28, BLACK, WIDTH//2, HEIGHT//2 - 30, "center")
        draw_text("Presiona Y para Sí, N para No", 20, GRAY, WIDTH//2, HEIGHT//2, "center")
        pygame.display.flip()
        # Esperar respuesta del usuario
        waiting = True
        result = False
        while waiting:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    waiting = False
                    self.running = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_y:
                        result = True
                        waiting = False
                    elif event.key == pygame.K_n:
                        result = False
                        waiting = False
        return result

    def main_loop(self):
        while self.running:
            clock.tick(FPS)
            # Actualizar timer si está activo
            if self.timer_active and self.state == "juego" and not self.game_over:
                self.timer += 1/60
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                if event.type == pygame.MOUSEBUTTONDOWN:
                    self.handle_click(event.pos)
                if event.type == pygame.KEYDOWN:
                    if self.editing_name:
                        if event.key == pygame.K_RETURN:
                            self.editing_name = False
                            if self.input_text.strip() != "":
                                self.name = validar_nombre(self.input_text)
                            self.input_text = ""
                        elif event.key == pygame.K_ESCAPE:
                            self.editing_name = False
                            self.input_text = ""
                        elif event.key == pygame.K_BACKSPACE:
                            self.input_text = self.input_text[:-1]
                        else:
                            if len(self.input_text) < MAX_NAME_LENGTH:
                                self.input_text += event.unicode
                    elif self.show_join_dialog:
                        if event.key == pygame.K_RETURN:
                            self.show_join_dialog = False
                            if self.input_text.strip() != "":
                                self.unirse_sala_con_codigo(self.input_text)
                            self.input_text = ""
                        elif event.key == pygame.K_ESCAPE:
                            self.show_join_dialog = False
                            self.input_text = ""
                        elif event.key == pygame.K_BACKSPACE:
                            self.input_text = self.input_text[:-1]
                        else:
                            if len(self.input_text) < 5:
                                self.input_text += event.unicode.upper()
                    elif event.key == pygame.K_ESCAPE:
                        if self.state == "juego":
                            self.confirmar_salida()
                        elif self.state == "sala":
                            self.abandonar()
                        else:
                            # Cerrar diálogos con ESC
                            self.show_modes_dialog = False
                            self.show_difficulty_dialog = False
                            self.show_records_dialog = False
                            self.show_join_dialog = False
            self.update()
            self.draw()
        pygame.quit()
        sys.exit()

# ---------------- EJECUCIÓN PRINCIPAL CON MANEJO DE ERRORES ----------------
if __name__ == "__main__":
    try:
        client = Client()
        client.main_loop()
    except Exception as e:
        print(f"Error crítico: {e}")
        import traceback
        traceback.print_exc()
        try:
            pygame.quit()
        except:
            pass