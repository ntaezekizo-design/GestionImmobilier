"""
Création d'une icône ICO pour le raccourci desktop
"""
import struct
import os

# Créer une simple icône 32x32 orange avec cartes
# Format ICO simplifié
def create_simple_ico(path):
    """Crée un fichier ICO minimaliste"""
    # En-tête ICO
    ico_header = bytearray([
        0x00, 0x00,        # Réservé
        0x01, 0x00,        # Type ICO
        0x01, 0x00,        # Nombre d'images
    ])
    
    # Répertoire des images (1 image 32x32 avec 24 bits de couleur)
    img_dir = bytearray([
        0x20,              # Largeur (32)
        0x20,              # Hauteur (32)
        0x00,              # Palette (0 = aucune)
        0x00,              # Réservé
        0x01, 0x00,        # Plans couleur
        0x18, 0x00,        # Bits par pixel (24)
        0x00, 0x04, 0x00, 0x00,  # Taille des données (1024 octets)
        0x16, 0x00, 0x00, 0x00,  # Offset dans le fichier (22 + taille_dir)
    ])
    
    # Données BMP simplifié (32x32, orange avec un carré blanc au centre pour ressembler à une carte)
    # Pour simplifier, on crée juste un gradient orange
    bmp_data = bytearray()
    
    # BMP info header (40 octets)
    bmp_header = bytearray([
        0x28, 0x00, 0x00, 0x00,  # Taille du header
        0x20, 0x00, 0x00, 0x00,  # Largeur (32)
        0x40, 0x00, 0x00, 0x00,  # Hauteur (64 = 32*2 pour les lignes + masque)
        0x01, 0x00,              # Plans
        0x18, 0x00,              # 24 bits
        0x00, 0x00, 0x00, 0x00,  # Pas de compression
        0x00, 0x00, 0x00, 0x00,  # Taille image
        0xC4, 0x0E, 0x00, 0x00,  # Résolution X
        0xC4, 0x0E, 0x00, 0x00,  # Résolution Y
        0x00, 0x00, 0x00, 0x00,  # Palette
        0x00, 0x00, 0x00, 0x00,  # Couleurs importantes
    ])
    
    bmp_data.extend(bmp_header)
    
    # Données pixels (orange #E8460A)
    # Format BGR pour BMP
    orange_bgr = bytes([0x0A, 0x46, 0xE8])  # B, G, R
    white_bgr  = bytes([0xFF, 0xFF, 0xFF])
    black_bgr  = bytes([0x00, 0x00, 0x00])
    
    # Remplir 32x32 avec orange, puis un carré blanc au centre
    for y in range(32):
        for x in range(32):
            # Carré blanc au centre (12-20, 12-20)
            if 12 <= x < 20 and 12 <= y < 20:
                bmp_data.extend(white_bgr)
            else:
                bmp_data.extend(orange_bgr)
    
    # Masque noir (32x32)
    for y in range(32):
        for x in range(32):
            bmp_data.extend(black_bgr)
    
    # Assembler le fichier ICO
    ico_file = ico_header + img_dir + bmp_data
    
    with open(path, 'wb') as f:
        f.write(ico_file)
    
    print(f"✓ Icône créée : {path}")

if __name__ == '__main__':
    icon_path = os.path.join(
        os.path.dirname(__file__),
        'icon.ico'
    )
    create_simple_ico(icon_path)
