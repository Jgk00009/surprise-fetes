import json
import os
import random
import re
import time
from html import escape
from flask import Flask, redirect, render_template_string, request, session, url_for

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change-moi-en-secret-local")

FICHIER_JOUEURS = os.path.join(os.path.dirname(__file__), "joueurs.json")
DUREE_MOT_SECONDES = 20
DUREE_CLIC_SECONDES = 10
OBJECTIF_CLICS = 35

MOTS_CAMARADES = [
    ("NOTE", "Ce qu'on attend avec espoir après un examen."),
    ("PAUSE", "Moment sacré pour souffler entre deux cours."),
    ("CAHIER", "Là où on note les formules qu'on promet de réviser."),
    ("DIPLOME", "Le grand objectif au bout des années d'études."),
    ("CAFE", "La boisson qui sauve les révisions matinales."),
]

ENVELOPPES_FAMILLE = [
    ("Enveloppe Dorée", "Une étoile pour guider chacun de tes pas cette année."),
    ("Enveloppe Rouge", "Un grand éclat de rire partagé autour de la table."),
    ("Enveloppe Verte", "La santé, la paix et la sérénité au quotidien."),
    ("Enveloppe Bleue", "De beaux voyages et des retrouvailles sans fin."),
    ("Enveloppe Argent", "La gratitude pour tout ce qui nous rassemble."),
]

CONFIG_GROUPES = {
    "camarades": {
        "titre": "Fêtes — Camarades",
        "mode": "mot",
        "fete": "Joyeux Noël",
    },
    "amis": {
        "titre": "Fêtes — Amis",
        "mode": "clic",
        "fete": "Joyeux Noël",
    },
    "famille": {
        "titre": "Fêtes — Famille",
        "mode": "tirage",
        "fete": "Joyeux Noël",
    },
}

BONUS_MESSAGES = {
    "indrazin": "Coffre débloqué : que cette nouvelle année soit à la hauteur de tes projets !",
}

PAGE_HTML = """
<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ titre }}</title>
  <style>
    * { box-sizing: border-box; }
    body {
      font-family: "Trebuchet MS", Arial, sans-serif;
      max-width: 700px;
      margin: 24px auto 40px;
      padding: 0 16px 40px;
      color: #1f2937;
      background: radial-gradient(circle at top, #1e3a5f 0%, #0f172a 65%, #090d16 100%);
      min-height: 100vh;
      position: relative;
      overflow-x: hidden;
    }
    .guirlande {
      display: flex;
      justify-content: space-around;
      align-items: center;
      padding: 8px 6px 14px;
      position: relative;
      z-index: 2;
    }
    .guirlande i {
      display: block;
      width: 12px;
      height: 16px;
      border-radius: 50%;
      animation: clignote 1.5s infinite alternate;
    }
    .guirlande i:nth-child(odd) { background: #ef4444; box-shadow: 0 0 10px #ef4444; }
    .guirlande i:nth-child(even) { background: #22c55e; box-shadow: 0 0 10px #22c55e; animation-delay: 0.45s; }
    @keyframes clignote {
      from { opacity: 0.45; transform: scale(0.92); }
      to { opacity: 1; transform: scale(1.1); }
    }
    .flocons {
      position: fixed;
      inset: 0;
      pointer-events: none;
      overflow: hidden;
      z-index: 0;
    }
    .flocons span {
      position: absolute;
      top: -10%;
      color: rgba(255, 255, 255, 0.7);
      font-size: 18px;
      animation: neige 9s linear infinite;
    }
    .flocons span:nth-child(1) { left: 8%; animation-duration: 8s; }
    .flocons span:nth-child(2) { left: 24%; animation-duration: 11s; animation-delay: 1s; }
    .flocons span:nth-child(3) { left: 42%; animation-duration: 9.5s; animation-delay: 2s; }
    .flocons span:nth-child(4) { left: 61%; animation-duration: 10.5s; animation-delay: 0.5s; }
    .flocons span:nth-child(5) { left: 78%; animation-duration: 8.5s; animation-delay: 3s; }
    .flocons span:nth-child(6) { left: 91%; animation-duration: 12s; animation-delay: 1.5s; }
    @keyframes neige {
      0% { transform: translateY(-10vh) translateX(0); }
      100% { transform: translateY(110vh) translateX(24px); }
    }
    h1, p, form, .carte { position: relative; z-index: 1; }
    h1 {
      color: #fef3c7;
      text-shadow: 0 2px 12px rgba(0, 0, 0, 0.5);
      margin-top: 4px;
    }
    input, button {
      padding: 10px 14px;
      font-size: 16px;
      margin-top: 8px;
      border-radius: 10px;
      border: 1px solid #9ca3af;
    }
    button {
      cursor: pointer;
      background: #b91c1c;
      color: #fff;
      border: none;
      font-weight: bold;
    }
    button:hover { background: #991b1b; }
    button.secondaire { background: #166534; color: #fff; }
    button.secondaire:hover { background: #14532d; }
    .carte {
      margin-top: 18px;
      padding: 24px;
      border: 2px solid #eab308;
      border-radius: 16px;
      background: rgba(255, 251, 235, 0.96);
      box-shadow: 0 14px 35px rgba(0, 0, 0, 0.35);
    }
    .badge-noel {
      display: inline-block;
      padding: 4px 10px;
      border-radius: 999px;
      background: #fef3c7;
      border: 1px solid #d97706;
      color: #92400e;
      font-size: 13px;
      font-weight: bold;
      margin-bottom: 10px;
    }
    .chrono { font-size: 20px; font-weight: bold; color: #b91c1c; margin: 12px 0; }
    .indice { background: #eef2ff; padding: 12px; border-radius: 10px; margin: 12px 0; border-left: 4px solid #4f46e5; }
    .erreur { color: #b91c1c; font-weight: bold; margin-top: 10px; }
    .masque { letter-spacing: 4px; font-size: 22px; font-family: monospace; }
    .zone-clic {
      margin: 18px 0;
      padding: 28px;
      text-align: center;
      border: 2px dashed #dc2626;
      border-radius: 14px;
      background: #fef2f2;
    }
    .btn-clic {
      font-size: 21px;
      padding: 18px 30px;
      background: linear-gradient(135deg, #dc2626, #b91c1c);
      border-radius: 999px;
      box-shadow: 0 8px 20px rgba(185, 28, 28, 0.35);
    }
    .compteur { font-size: 24px; font-weight: bold; margin-bottom: 12px; color: #7f1d1d; }
    .grille-cartes {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      gap: 12px;
      margin-top: 16px;
    }
    .carte-tirage {
      padding: 18px;
      border-radius: 12px;
      background: linear-gradient(180deg, #fef3c7, #fde68a);
      border: 2px solid #d97706;
      color: #78350f;
      font-weight: bold;
    }
    .carte-tirage:hover { background: linear-gradient(180deg, #fde68a, #fcd34d); }
    .confettis {
      position: fixed;
      inset: 0;
      pointer-events: none;
      z-index: 3;
      overflow: hidden;
    }
    .confettis i {
      position: absolute;
      top: -12px;
      width: 10px;
      height: 16px;
      border-radius: 2px;
      animation: tomber 3.2s ease-in forwards;
    }
    @keyframes tomber {
      0% { transform: translateY(0) rotate(0deg); opacity: 1; }
      100% { transform: translateY(100vh) rotate(540deg); opacity: 0; }
    }
    a { color: #fde68a; }
    .carte a { color: #991b1b; font-weight: bold; }
  </style>
</head>
<body>
  <div class="flocons" aria-hidden="true">
    <span>❄</span><span>❅</span><span>✦</span><span>❄</span><span>❅</span><span>✦</span>
  </div>
  <div class="guirlande" aria-hidden="true">
    <i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i>
  </div>

  <h1>🎄 {{ titre }}</h1>

  {% if etape == "inscription" %}
    <div class="carte">
      <div class="badge-noel">Édition de Noël</div>
      <p>Inscris-toi avec ton pseudo pour lancer le jeu de ce groupe :</p>
      {% if mode == "mot" %}
        <p><strong>Mini-jeu :</strong> Mot mystère ({{ duree_mot }} s, 5 mots différents, rejouable à volonté).</p>
      {% elif mode == "clic" %}
        <p><strong>Mini-jeu :</strong> Défi clic ({{ objectif_clics }} clics en {{ duree_clic }} s, rejouable à volonté).</p>
      {% elif mode == "tirage" %}
        <p><strong>Mini-jeu :</strong> Tirage d'enveloppes (choisis une enveloppe surprise, sans chrono).</p>
      {% endif %}
      <form method="post">
        <input type="hidden" name="action" value="inscrire">
        <label for="pseudo">Ton pseudo :</label><br>
        <input id="pseudo" name="pseudo" maxlength="30" placeholder="Ex. indrazin" required>
        <button type="submit">Commencer</button>
      </form>
    </div>

  {% elif etape == "mot" %}
    <div class="carte">
      <div class="badge-noel">Défi Lutin</div>
      <p>Joueur : <strong>{{ pseudo }}</strong> · Essai #{{ essais_groupe }}</p>
      <div class="chrono">Temps restant : <span id="temps">{{ temps_restant }}</span> s</div>
      <div class="indice"><strong>Indice :</strong> {{ indice }}</div>
      <p>Format : <span class="masque">{{ masque }}</span></p>
      {% if erreur %}<p class="erreur">{{ erreur }}</p>{% endif %}
      <form id="form-mot" method="post">
        <input type="hidden" name="action" value="deviner_mot">
        <label for="proposition">Ta proposition :</label><br>
        <input id="proposition" name="proposition" autocomplete="off" placeholder="Écris le mot..." required>
        <button type="submit">Valider</button>
      </form>
      <form method="post" style="margin-top: 10px;">
        <input type="hidden" name="action" value="nouveau_mot">
        <button type="submit" class="secondaire">Tirer un autre mot</button>
      </form>
    </div>
    <script>
      let restant = {{ temps_restant }};
      const spanTemps = document.getElementById("temps");
      const formMot = document.getElementById("form-mot");
      const timer = setInterval(() => {
        restant -= 1;
        if (restant <= 0) {
          clearInterval(timer);
          spanTemps.textContent = "0";
          window.location.href = "{{ url_for('jeu_groupe', groupe=groupe, expire=1) }}";
        } else {
          spanTemps.textContent = String(restant);
        }
      }, 1000);
      formMot.addEventListener("submit", () => clearInterval(timer));
    </script>

  {% elif etape == "clic" %}
    <div class="carte">
      <div class="badge-noel">Sprint du Traîneau</div>
      <p>Joueur : <strong>{{ pseudo }}</strong></p>
      <div class="chrono">Temps restant : <span id="temps-clic">{{ duree_clic }}</span> s</div>
      {% if erreur %}<p class="erreur">{{ erreur }}</p>{% endif %}
      <div class="zone-clic">
        <div class="compteur"><span id="nb-clics">0</span> / {{ objectif_clics }} clics</div>
        <button type="button" id="btn-clic" class="btn-clic">CLIQUE !</button>
      </div>
      <form id="form-clic" method="post">
        <input type="hidden" name="action" value="valider_clic">
        <input type="hidden" id="clics-input" name="clics" value="0">
      </form>
    </div>
    <script>
      const objectif = {{ objectif_clics }};
      const dureeMax = {{ duree_clic }};
      let clics = 0;
      let restant = dureeMax;
      let termine = false;
      const btnClic = document.getElementById("btn-clic");
      const nbClics = document.getElementById("nb-clics");
      const spanTemps = document.getElementById("temps-clic");
      const formClic = document.getElementById("form-clic");
      const clicsInput = document.getElementById("clics-input");
      function envoyerResultat() {
        if (termine) return;
        termine = true;
        clearInterval(timer);
        clicsInput.value = String(clics);
        formClic.submit();
      }
      const timer = setInterval(() => {
        restant -= 1;
        if (restant <= 0) {
          spanTemps.textContent = "0";
          envoyerResultat();
        } else {
          spanTemps.textContent = String(restant);
        }
      }, 1000);
      btnClic.addEventListener("click", () => {
        if (termine) return;
        clics += 1;
        nbClics.textContent = String(clics);
        if (clics >= objectif) envoyerResultat();
      });
    </script>

  {% elif etape == "tirage" %}
    <div class="carte">
      <div class="badge-noel">Cadeaux sous le sapin</div>
      <p>Joueur : <strong>{{ pseudo }}</strong> — Choisis une enveloppe à ouvrir :</p>
      <form method="post">
        <input type="hidden" name="action" value="tirer_enveloppe">
        <div class="grille-cartes">
          {% for i, nom in enveloppes %}
            <button type="submit" name="choix_env" value="{{ i }}" class="carte-tirage">
              🎁 {{ nom }}
            </button>
          {% endfor %}
        </div>
      </form>
    </div>

  {% elif etape == "fin" %}
    <div class="confettis" id="confettis" aria-hidden="true"></div>
    <div class="carte">
      <div class="badge-noel">Surprise débloquée</div>
      <h2>✨ {{ message_principal }}</h2>
      <p>{{ detail_jeu }}</p>
      {% if bonus %}<p><em>{{ bonus }}</em></p>{% endif %}
    </div>
    <p style="margin-top: 18px;">
      <a href="{{ url_for('jeu_groupe', groupe=groupe, rejouer=1) }}">Rejouer</a> ·
      <a href="{{ url_for('jeu_groupe', groupe=groupe, reset=1) }}">Changer de pseudo</a>
    </p>
    <script>
      const zone = document.getElementById("confettis");
      const couleurs = ["#ef4444", "#22c55e", "#eab308", "#38bdf8", "#f472b6"];
      for (let i = 0; i < 36; i++) {
        const piece = document.createElement("i");
        piece.style.left = (Math.random() * 100) + "%";
        piece.style.background = couleurs[i % couleurs.length];
        piece.style.animationDelay = (Math.random() * 0.8) + "s";
        zone.appendChild(piece);
      }
      setTimeout(() => zone.remove(), 4200);
    </script>
  {% endif %}

  <p style="margin-top: 32px; font-size: 14px;">
    Groupes :
    <a href="/jeu/camarades">Camarades</a> ·
    <a href="/jeu/amis">Amis</a> ·
    <a href="/jeu/famille">Famille</a>
  </p>
</body>
</html>
"""


def normaliser_mot(texte: str) -> str:
    return re.sub(r"\s+", "", (texte or "").strip().upper())


def nettoyer_pseudo(texte: str) -> str:
    propre = re.sub(r"\s+", " ", (texte or "").strip())
    return propre[:30]


def construire_masque(mot: str) -> str:
    return " ".join("-" if ch.isalpha() else ch for ch in mot)


def charger_joueurs() -> dict:
    if not os.path.exists(FICHIER_JOUEURS):
        return {}
    try:
        with open(FICHIER_JOUEURS, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def sauvegarder_joueurs(data: dict) -> None:
    with open(FICHIER_JOUEURS, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def tirer_nouvel_index(total: int, precedent: int | None) -> int:
    if total <= 1:
        return 0
    candidats = [i for i in range(total) if i != precedent]
    return random.choice(candidats)


def enregistrer_victoire(cle_groupe: str, pseudo: str) -> None:
    joueurs = charger_joueurs()
    profil = joueurs.setdefault(cle_groupe, {}).setdefault(
        pseudo.lower(), {"pseudo": pseudo, "essais": 0, "victoires": 0}
    )
    profil["pseudo"] = pseudo
    profil["victoires"] += 1
    sauvegarder_joueurs(joueurs)


@app.route("/")
def accueil():
    return (
        "<h1>🎄 Choisis ton lien de groupe</h1>"
        "<ul>"
        '<li><a href="/jeu/camarades">Camarades (Mot mystère)</a></li>'
        '<li><a href="/jeu/amis">Amis (Défi clic)</a></li>'
        '<li><a href="/jeu/famille">Famille (Tirage d\'enveloppes)</a></li>'
        "</ul>"
    )


@app.route("/jeu/<groupe>", methods=["GET", "POST"])
def jeu_groupe(groupe):
    cle_groupe = groupe.lower()
    config = CONFIG_GROUPES.get(cle_groupe)
    if not config:
        return "Groupe inconnu.", 404

    mode = config["mode"]
    cle_pseudo = f"pseudo_{cle_groupe}"
    cle_index = f"idx_{cle_groupe}"
    cle_debut = f"debut_{cle_groupe}"
    cle_fini = f"fini_{cle_groupe}"
    cle_essais = f"essais_{cle_groupe}"
    cle_erreur = f"erreur_{cle_groupe}"
    cle_detail = f"detail_{cle_groupe}"

    if request.args.get("reset") == "1":
        for k in (cle_pseudo, cle_index, cle_debut, cle_fini, cle_essais, cle_erreur, cle_detail):
            session.pop(k, None)
        return redirect(url_for("jeu_groupe", groupe=cle_groupe))

    if request.args.get("rejouer") == "1" and session.get(cle_pseudo):
        session[cle_fini] = False
        session[cle_debut] = time.time()
        session[cle_erreur] = ""
        if mode == "mot":
            session[cle_index] = tirer_nouvel_index(len(MOTS_CAMARADES), session.get(cle_index))
        return redirect(url_for("jeu_groupe", groupe=cle_groupe))

    if request.args.get("expire") == "1" and session.get(cle_pseudo) and mode == "mot":
        session[cle_index] = tirer_nouvel_index(len(MOTS_CAMARADES), session.get(cle_index))
        session[cle_debut] = time.time()
        session[cle_erreur] = f"Temps écoulé ({DUREE_MOT_SECONDES} s) ! Nouveau mot tiré."
        return redirect(url_for("jeu_groupe", groupe=cle_groupe))

    if request.method == "POST":
        action = request.form.get("action")

        if action == "inscrire":
            pseudo = nettoyer_pseudo(request.form.get("pseudo", ""))
            if pseudo:
                session[cle_pseudo] = pseudo
                session[cle_fini] = False
                session[cle_debut] = time.time()
                session[cle_essais] = 0
                session[cle_erreur] = ""
                session[cle_index] = random.randrange(len(MOTS_CAMARADES))

                joueurs = charger_joueurs()
                profil = joueurs.setdefault(cle_groupe, {}).setdefault(
                    pseudo.lower(), {"pseudo": pseudo, "essais": 0, "victoires": 0}
                )
                profil["pseudo"] = pseudo
                sauvegarder_joueurs(joueurs)
            return redirect(url_for("jeu_groupe", groupe=cle_groupe))

        pseudo = session.get(cle_pseudo)
        if not pseudo:
            return redirect(url_for("jeu_groupe", groupe=cle_groupe))

        if action == "nouveau_mot" and mode == "mot":
            session[cle_index] = tirer_nouvel_index(len(MOTS_CAMARADES), session.get(cle_index))
            session[cle_debut] = time.time()
            session[cle_erreur] = "Nouveau mot tiré, chrono reparti."
            return redirect(url_for("jeu_groupe", groupe=cle_groupe))

        if action == "deviner_mot" and mode == "mot":
            debut = float(session.get(cle_debut, time.time()))
            idx = int(session.get(cle_index, 0)) % len(MOTS_CAMARADES)
            mot_cible, _ = MOTS_CAMARADES[idx]
            session[cle_essais] = int(session.get(cle_essais, 0)) + 1

            if time.time() - debut > DUREE_MOT_SECONDES:
                session[cle_index] = tirer_nouvel_index(len(MOTS_CAMARADES), idx)
                session[cle_debut] = time.time()
                session[cle_erreur] = "Trop tard ! Nouveau mot tiré."
                return redirect(url_for("jeu_groupe", groupe=cle_groupe))

            if normaliser_mot(request.form.get("proposition", "")) == normaliser_mot(mot_cible):
                session[cle_fini] = True
                session[cle_detail] = f"Mot mystère trouvé : {mot_cible}."
                enregistrer_victoire(cle_groupe, pseudo)
            else:
                session[cle_index] = tirer_nouvel_index(len(MOTS_CAMARADES), idx)
                session[cle_debut] = time.time()
                session[cle_erreur] = "Raté ! Essaie un autre mot."
            return redirect(url_for("jeu_groupe", groupe=cle_groupe))

        if action == "valider_clic" and mode == "clic":
            try:
                clics = max(0, min(int(request.form.get("clics", "0")), 500))
            except ValueError:
                clics = 0
            if clics >= OBJECTIF_CLICS:
                session[cle_fini] = True
                session[cle_detail] = f"Défi clic réussi : {clics}/{OBJECTIF_CLICS} clics."
                enregistrer_victoire(cle_groupe, pseudo)
            else:
                session[cle_debut] = time.time()
                session[cle_erreur] = f"Il te manquait {OBJECTIF_CLICS - clics} clic(s) ! Réessaie."
            return redirect(url_for("jeu_groupe", groupe=cle_groupe))

        if action == "tirer_enveloppe" and mode == "tirage":
            try:
                idx_env = int(request.form.get("choix_env", "0")) % len(ENVELOPPES_FAMILLE)
            except ValueError:
                idx_env = random.randrange(len(ENVELOPPES_FAMILLE))
            nom_env, texte_env = ENVELOPPES_FAMILLE[idx_env]
            session[cle_fini] = True
            session[cle_detail] = f"{nom_env} : {texte_env}"
            enregistrer_victoire(cle_groupe, pseudo)
            return redirect(url_for("jeu_groupe", groupe=cle_groupe))

    pseudo = session.get(cle_pseudo)
    if not pseudo:
        return render_template_string(
            PAGE_HTML,
            titre=config["titre"],
            etape="inscription",
            mode=mode,
            groupe=cle_groupe,
            duree_mot=DUREE_MOT_SECONDES,
            duree_clic=DUREE_CLIC_SECONDES,
            objectif_clics=OBJECTIF_CLICS,
        )

    if session.get(cle_fini):
        return render_template_string(
            PAGE_HTML,
            titre=config["titre"],
            etape="fin",
            groupe=cle_groupe,
            message_principal=f"{config['fete']} {escape(pseudo)}",
            detail_jeu=session.get(cle_detail, ""),
            bonus=BONUS_MESSAGES.get(pseudo.lower(), ""),
        )

    erreur = session.pop(cle_erreur, "")

    if mode == "clic":
        return render_template_string(
            PAGE_HTML,
            titre=config["titre"],
            etape="clic",
            groupe=cle_groupe,
            pseudo=escape(pseudo),
            duree_clic=DUREE_CLIC_SECONDES,
            objectif_clics=OBJECTIF_CLICS,
            erreur=erreur,
        )

    if mode == "tirage":
        return render_template_string(
            PAGE_HTML,
            titre=config["titre"],
            etape="tirage",
            groupe=cle_groupe,
            pseudo=escape(pseudo),
            enveloppes=[(i, nom) for i, (nom, _) in enumerate(ENVELOPPES_FAMILLE)],
        )

    idx = int(session.get(cle_index, 0)) % len(MOTS_CAMARADES)
    mot_cible, indice = MOTS_CAMARADES[idx]
    debut = float(session.get(cle_debut, time.time()))
    temps_restant = max(1, int(DUREE_MOT_SECONDES - (time.time() - debut)))

    return render_template_string(
        PAGE_HTML,
        titre=config["titre"],
        etape="mot",
        groupe=cle_groupe,
        pseudo=escape(pseudo),
        essais_groupe=int(session.get(cle_essais, 0)) + 1,
        temps_restant=temps_restant,
        indice=indice,
        masque=construire_masque(mot_cible),
        erreur=erreur,
    )


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "1") == "1")