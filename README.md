# Sicame D2L - Home Assistant Integration

Intégration Home Assistant pour suivre la consommation électrique via un composant TIC Sicame D2L connecté à un compteur Linky.

## Prérequis

- Un composant TIC Sicame D2L connecté à votre compteur Linky
- Un compte sur la plateforme Consospy (ou équivalent Sicame)
- Votre identifiant et mot de passe Consospy
- Home Assistant 2024.2 ou supérieur

## Installation via HACS

### 1. Ajouter le dépôt personnalisé

1. Ouvrez HACS dans Home Assistant
2. Allez dans **Intégrations**
3. Cliquez sur les 3 points en haut à droite → **Dépôts personnalisés**
4. Ajoutez l'URL de ce dépôt avec la catégorie **Intégration**
5. Cliquez sur **Ajouter**

### 2. Installer l'intégration

1. Recherchez **Sicame D2L** dans HACS
2. Cliquez sur **Télécharger**
3. Redémarrez Home Assistant

### 3. Configuration

1. Allez dans **Paramètres** → **Appareils et services**
2. Cliquez sur **Ajouter une intégration**
3. Recherchez **Sicame D2L**
4. Entrez vos identifiants Consospy
5. Si vous avez plusieurs modules D2L, sélectionnez celui à configurer
6. Répétez l'opération pour chaque module

## Capteurs créés

### Énergie (compatibles Tableau de bord Énergie)

| Capteur | Description |
|---------|-------------|
| Consommation totale | Somme des index selon le contrat - **à sélectionner dans le suivi énergie** |
| Index Base / HC / HP / EJP / Tempo | Index détaillés selon votre type de contrat |
| Énergie active injectée (EAIT) | Énergie injectée (production solaire), si disponible |

### Puissance (temps réel, estimée P = U × I)

| Capteur | Description |
|---------|-------------|
| Puissance Phase 1/2/3 | Puissance estimée par phase (W), sans facteur de puissance |
| Puissance totale | Somme des puissances des 3 phases (W) |

### Courant (temps réel)

| Capteur | Description |
|---------|-------------|
| Intensité Phase 1/2/3 | Courant par phase (A) |
| Intensité souscrite | ISOUSC - abonnement (A, diagnostic) |
| Type de contrat | Type de contrat renvoyé par l'API, ex. TEMPO (diagnostic) |

## Intégration au Tableau de bord Énergie

1. Allez dans **Paramètres** → **Tableau de bord Énergie**
2. Dans **Électricité utilisée**, cliquez sur **Ajouter une source**
3. Sélectionnez le capteur **Consommation totale**
4. Enregistrez

Les données apparaîtront progressivement dans votre tableau de bord.

## Types de contrats supportés

- **Base** : index unique
- **Heures Creuses / Heures Pleines** : index HC + HP
- **EJP** : Heures Normales + Heures de Pointe Mobile
- **Tempo** : 6 index (HC/HP × Jours Bleus/Blancs/Rouges)

Le type de contrat est détecté automatiquement via l'API (renvoyé sous
forme de chaîne, ex. `TEMPO`). Les index sont exprimés en **Wh**.

> Note : le capteur **Énergie active injectée (EAIT)** reste à `inconnu` si
> vous n'avez pas de production solaire (l'API renvoie `null`).

## Renouvellement de la clé API

La clé API Sicame expire après un mois. L'intégration la renouvelle
automatiquement à l'aide de vos identifiants stockés. En cas d'échec
(changement de mot de passe), une demande de ré-authentification vous
sera présentée automatiquement.

## Fréquence de mise à jour

Les données sont rafraîchies toutes les **2 minutes**.

## Structure du projet

```
custom_components/sicame_d2l/
├── __init__.py          # Initialisation de l'intégration
├── api.py               # Client API Sicame D2L
├── config_flow.py       # Configuration via l'interface + reauth
├── const.py             # Constantes
├── coordinator.py       # Mise à jour des données + renouvellement clé API
├── manifest.json        # Manifest de l'intégration
├── sensor.py            # Entités capteurs
├── strings.json         # Chaînes de traduction (source)
└── translations/
    ├── en.json
    └── fr.json
```

## API utilisée

Cette intégration utilise l'API [Sicame D2L](https://d2lapi.sicame.io/swagger/index.html) :
- Authentification par clé API (obtenue via login/mot de passe)
- Récupération des index TIC (énergie)
- Récupération des courants (intensité par phase)
- Récupération de l'état (ISOUSC)
- Détection automatique du type de contrat

## Avant de publier

N'oubliez pas de mettre à jour dans `manifest.json` :
- `codeowners` : votre pseudo GitHub
- `documentation` et `issue_tracker` : l'URL de votre dépôt

## Licence

MIT
