# Usine à Reels de Jarvis

Fabrique chaque dimanche (et à la demande) des Reels Instagram de 25-35 s pour **Pollen Rare** (@polllenrare) et
**Ocean Brothers** (@oceanbrothersedition), les dépose pour validation dans le **Studio d'Echo** (page Jarvis),
puis en brouillon Metricool. **Rien n'est publié sans le bouton Valider de Brice.**

## Chaîne
1. **Scénario** : Claude écrit 5-6 plans (texte à l'écran, légende, hashtags) en respectant le style de la marque
   (`usine/marques.json`) et les refus passés (`refus.json`).
2. **Plans** : mode `stock` = vraies vidéos Pexels (gratuit, licence commerciale, sans crédit obligatoire) ;
   mode `ia` = plans générés par l'API Runway (Kling 3.0 Pro par défaut, Veo 3.1 Fast possible), jamais de gros plan de mains IA.
3. **Contrôle qualité** : 6 images par plan jugées par Claude vision (mains, visages, texte parasite, logos tiers) ;
   un nouveau plan au maximum en cas de rejet.
4. **Montage** (`usine/montage.py`, ffmpeg) : 1080x1920, fondus enchaînés, textes lisibles (bandeau), carte de fin, nappe musicale
   générée (libre de droits par construction).
5. **Livraison** : le lot (`.mp4`, `.jpg` aperçu, `.json` fiche) est ajouté au dossier `media/` du dépôt. Les liens
   `raw.githubusercontent.com/Took1033/QG/main/media/...` sont publics si le dépôt est public : Metricool récupère la vidéo par ce lien.
6. **Pont vers Jarvis** (côté Claude, tâche QG horaire) : lit les nouvelles fiches de `media/`, écrit chaque fiche dans la collection
   `studio` de la page Jarvis (poster en data:image, `video_mp4` = lien raw), crée le brouillon Metricool
   (draft=true, autoPublish=false, isAiGenerated selon le mode). À la validation dans le Studio, le QG passe le brouillon en programmé.
   À un refus, le QG ajoute la raison dans `refus.json` (commit) : l'usine ne refera plus ce défaut.

## Lancer
- **Automatique** : dimanche 15h (Paris).
- **Manuel** : onglet *Actions* > *Usine à Reels* > *Run workflow* (marque, nombre, mode, sujet).
- **Depuis Jarvis** : une demande QG « fabrique 1 Reel Pollen Rare sur les semis d'hiver » → le QG appelle
  `POST /repos/Took1033/QG/dispatches` avec `{"event_type":"reels","client_payload":{"marque":"pollenrare","nombre":"1","sujet":"semis d'hiver"}}`.

## Secrets à renseigner (Settings > Secrets and variables > Actions) — jamais dans le chat
| Secret | Obligatoire | Où le créer | Coût |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | oui | console.anthropic.com > API keys (mettre une limite de dépense mensuelle, ex. 10 $) | ~3-6 $/mois estimé |
| `PEXELS_API_KEY` | oui (mode stock) | pexels.com/api (gratuit) | 0 € |
| `RUNWAYML_API_SECRET` | non (mode ia seulement) | dev.runwayml.com (crédits prépayés) | voir tableau |

Variables facultatives (onglet *Variables*) : `CLAUDE_MODELE`, `RUNWAY_MODELE` (kling3.0_pro, veo3.1_fast, gen4.5…), `MAX_PLANS_IA` (plafond de plans IA par exécution, 12 par défaut).

## Coûts estimés (16 Reels/mois, 5-6 plans de 5 s, +50 % de rejets)
| Mode | Vidéo | Claude | Total |
|---|---|---|---|
| stock (Pexels) | 0 € | ~3-6 $ | **~5 €/mois** |
| mixte (2 plans IA/Reel, Kling 3.0 Pro 0,12 $/s) | ~29 $ | ~4-7 $ | **~30-35 €/mois** |
| IA complète (Kling 3.0 Pro) | ~72 $ | ~5-8 $ | **~75 €/mois** |
| IA complète (Veo 3.1 Fast, dès 0,10 $/s) | ~60 $ | ~5-8 $ | **~65 €/mois** |
GitHub Actions : 0 € (dépôt public = minutes illimitées). Prix Runway lus sur docs.dev.runwayml.com le 5 déc. 2026.

## Limites connues
- La page Jarvis ne peut pas lire une vidéo hébergée ailleurs (sécurité de la page) : le Studio montre l'aperçu et ouvre la vidéo dans un onglet.
- Ocean Brothers : aucune vidéo réelle de la veste tant que l'échantillon n'est pas reçu ; les Reels sont des teasers d'ambiance.
- Les appels Runway (`usine/sources.py`) suivent la doc publique mais n'ont pas encore été testés avec une vraie clé.
