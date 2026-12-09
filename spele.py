# ==============================================================================
# MONĒTU VĀCĒJS v0.1 (Sākuma spēle 10. klasei ar Pygame)
# ==============================================================================
# Pirms palaišanas terminālī uzinstalē pygame:
#     python -m pip install pygame
# Vadība: bultiņu taustiņi (← ↑ ↓ →). Mērķis: savākt dzeltenās monētas!
# ==============================================================================

import pygame
import random

pygame.init()

# --- 1. IESTATĪJUMI (DROŠI MAINI ŠĪS VĒRTĪBAS!) ---
PLATUMS = 600
AUGSTUMS = 400
FONA_KRASA = (25, 30, 45)        # Tumši zils fons (R, G, B)
SPELETAJA_KRASA = (50, 200, 120) # Zaļš spēlētājs
MONETAS_KRASA = (255, 215, 0)    # Zelta monēta
TEKSTA_KRASA = (255, 255, 255)   # Balts teksts
ATRUMS = 5                       # Spēlētāja kustības ātrums

# --- 2. LOGA UN OBJEKTU IZVEIDE ---
ekrans = pygame.display.set_mode((PLATUMS, AUGSTUMS))
pygame.display.set_caption("Monētu vācējs v0.1")
pulkstenis = pygame.time.Clock()
fonts = pygame.font.SysFont("Arial", 24, bold=True)

# Spēlētājs un monēta kā taisnstūri: (x, y, platums, augstums)
speletajs = pygame.Rect(280, 180, 40, 40)
moneta = pygame.Rect(random.randint(20, PLATUMS - 45), random.randint(50, AUGSTUMS - 45), 25, 25)
punkti = 0

# --- 3. GALVENAIS SPĒLES CIKLS ---
darbojas = True
while darbojas:
    # A) Notikumu pārbaude (loga aizvēršana)
    for notikums in pygame.event.get():
        if notikums.type == pygame.QUIT:
            darbojas = False

    # B) Spēlētāja kustība ar bultiņām (un loga robežu pārbaude)
    taustini = pygame.key.get_pressed()
    if taustini[pygame.K_LEFT] and speletajs.left > 0:
        speletajs.x -= ATRUMS
    if taustini[pygame.K_RIGHT] and speletajs.right < PLATUMS:
        speletajs.x += ATRUMS
    if taustini[pygame.K_UP] and speletajs.top > 0:
        speletajs.y -= ATRUMS
    if taustini[pygame.K_DOWN] and speletajs.bottom < AUGSTUMS:
        speletajs.y += ATRUMS

    # C) Sadursmes pārbaude: vai spēlētājs pieskārās monētai?
    if speletajs.colliderect(moneta):
        punkti += 1
        moneta.x = random.randint(20, PLATUMS - 45)
        moneta.y = random.randint(50, AUGSTUMS - 45)

    # D) Zīmēšana uz ekrāna
    ekrans.fill(FONA_KRASA)
    pygame.draw.rect(ekrans, SPELETAJA_KRASA, speletajs)
    pygame.draw.ellipse(ekrans, MONETAS_KRASA, moneta)

    teksts = fonts.render(f"Punkti: {punkti}", True, TEKSTA_KRASA)
    ekrans.blit(teksts, (15, 12))

    pygame.display.flip()
    pulkstenis.tick(60)  # 60 kadri sekundē (FPS)

pygame.quit()
