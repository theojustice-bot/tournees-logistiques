"""Jeux de données : annexe du sujet et exemple du cours, + coordonnées de villes."""
import pandas as pd

# (lat, lon) — utilisées sans connexion internet
VILLES = {
    # annexe
    "Louisville": (38.2527, -85.7585), "Los Angeles": (34.0522, -118.2437),
    "Mexico": (19.4326, -99.1332), "Shenzhen": (22.5431, 114.0579), "Shenzehn": (22.5431, 114.0579),
    "Tunis": (36.8065, 10.1815), "Chicago": (41.8781, -87.6298),
    "San Francisco": (37.7749, -122.4194), "Bruxelles": (50.8503, 4.3517),
    "Sao Paulo": (-23.5505, -46.6333), "Pékin": (39.9042, 116.4074),
    "New Delhi": (28.6139, 77.2090), "Durban": (-29.8587, 31.0218),
    # exemple du cours
    "Rennes": (48.1173, -1.6778), "La Roche sur Yon": (46.6705, -1.4260),
    "Cholet": (47.0600, -0.8790), "Rezé": (47.1833, -1.5500),
    "St Herblain": (47.2122, -1.6497), "Vertou": (47.1690, -1.4700),
    "Carquefou": (47.2975, -1.4914),
    # autres villes courantes
    "Paris": (48.8566, 2.3522), "Lyon": (45.7640, 4.8357), "Marseille": (43.2965, 5.3698),
    "Lille": (50.6292, 3.0573), "Toulouse": (43.6047, 1.4442), "Bordeaux": (44.8378, -0.5792),
    "Nantes": (47.2184, -1.5536), "Strasbourg": (48.5734, 7.7521), "Londres": (51.5074, -0.1278),
    "Madrid": (40.4168, -3.7038), "Berlin": (52.5200, 13.4050), "Rome": (41.9028, 12.4964),
    "Amsterdam": (52.3676, 4.9041), "Hambourg": (53.5511, 9.9937), "Rotterdam": (51.9244, 4.4777),
    "New York": (40.7128, -74.0060), "Houston": (29.7604, -95.3698), "Toronto": (43.6532, -79.3832),
    "Montréal": (45.5017, -73.5673), "Shanghai": (31.2304, 121.4737), "Tokyo": (35.6762, 139.6503),
    "Séoul": (37.5665, 126.9780), "Singapour": (1.3521, 103.8198), "Mumbai": (19.0760, 72.8777),
    "Dubaï": (25.2048, 55.2708), "Le Caire": (30.0444, 31.2357), "Casablanca": (33.5731, -7.5898),
    "Lagos": (6.5244, 3.3792), "Johannesburg": (-26.2041, 28.0473), "Sydney": (-33.8688, 151.2093),
    "Buenos Aires": (-34.6037, -58.3816), "Rio de Janeiro": (-22.9068, -43.1729),
    "Lima": (-12.0464, -77.0428), "Bogota": (4.7110, -74.0721), "Istanbul": (41.0082, 28.9784),
    "Moscou": (55.7558, 37.6173),
}


def _jeu(usines, capacites, entrepots, demandes, couts):
    u = pd.DataFrame({"Usine": usines, "Latitude": [VILLES[x][0] for x in usines],
                      "Longitude": [VILLES[x][1] for x in usines], "Capacité": capacites,
                      "Coût production": [0.0] * len(usines)})
    e = pd.DataFrame({"Entrepôt": entrepots, "Latitude": [VILLES[x][0] for x in entrepots],
                      "Longitude": [VILLES[x][1] for x in entrepots], "Demande": demandes})
    c = pd.DataFrame(couts, index=usines, columns=entrepots, dtype=float)
    return u, e, c


def annexe():
    """Annexe du sujet — coût minimal attendu par la méthode des pénalités : 38 280 000 €."""
    return _jeu(
        ["Louisville", "Los Angeles", "Mexico", "Shenzhen", "Tunis"],
        [15000, 27000, 25000, 50000, 33000],
        ["Chicago", "San Francisco", "Bruxelles", "Sao Paulo", "Pékin", "New Delhi", "Durban"],
        [25000, 20000, 20000, 15000, 30000, 20000, 20000],
        [[50, 75, 700, 200, 900, 950, 450],
         [75, 50, 750, 220, 900, 960, 440],
         [130, 140, 750, 150, 960, 970, 500],
         [900, 940, 860, 900, 150, 300, 980],
         [600, 650, 200, 700, 500, 500, 700]],
    )


def exemple_cours():
    """Exemple du cours « Algorithme des pénalités » — résultat : 5 689 000 €."""
    return _jeu(
        ["Rennes", "La Roche sur Yon", "Cholet"], [13000, 16000, 11000],
        ["Rezé", "St Herblain", "Vertou", "Carquefou"], [15000, 6000, 9000, 10000],
        [[150, 90, 95, 136], [175, 170, 125, 190], [130, 120, 74, 173]],
    )


JEUX = {"Annexe du sujet (international)": annexe, "Exemple du cours (Pays de la Loire)": exemple_cours}
