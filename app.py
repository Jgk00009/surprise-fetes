import os
import time
import unicodedata
from flask import Flask, request, redirect, url_for, render_template_string, session

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-2027")

DUREE_CHARADE = 10  # secondes avant l'autodestruction


def normaliser_code(texte):
    sans_accents = "".join(
        c for c in unicodedata.normalize("NFD", texte)
        if unicodedata.category(c) != "Mn"
    )
    return sans_accents.strip().upper()


def make_avatar(bg, shirt, hair, skin="#e8b896", glasses=False, hat=None):
    glasses_svg = (
        '<rect x="23" y="21" width="7" height="5" rx="1.2" fill="none" stroke="#ffffff" stroke-width="1.4"/>'
        '<rect x="34" y="21" width="7" height="5" rx="1.2" fill="none" stroke="#ffffff" stroke-width="1.4"/>'
        '<line x1="30" y1="23.5" x2="34" y2="23.5" stroke="#ffffff" stroke-width="1.4"/>'
        if glasses else ""
    )
    if hat == "cap":
        hat_svg = (
            f'<path d="M21 19c2-7 20-7 22 0z" fill="{shirt}"/>'
            f'<rect x="20" y="18" width="28" height="3.5" rx="1.5" fill="{shirt}"/>'
        )
    elif hat == "bun":
        hat_svg = (
            f'<circle cx="32" cy="11" r="5" fill="{hair}"/>'
            f'<path d="M22 24c0-7 4.5-11 10-11s10 4 10 11v6H22z" fill="{hair}"/>'
        )
    elif hat == "bow":
        hat_svg = (
            f'<path d="M21 25c0-8 4.5-12 11-12s11 4 11 12v7H21z" fill="{hair}"/>'
            '<circle cx="41" cy="16" r="3" fill="#ff758f"/><circle cx="46" cy="16" r="3" fill="#ff758f"/>'
        )
    else:
        hat_svg = f'<path d="M22 23c0-7 4.5-11 10-11s10 4 10 11v4H22z" fill="{hair}"/>'

    return (
        f'<svg viewBox="0 0 64 64" width="54" height="54" aria-hidden="true">'
        f'<circle cx="32" cy="32" r="30" fill="{bg}" stroke="#f7e27c" stroke-width="2"/>'
        f'<path d="M15 56c2-11 9-16 17-16s15 5 17 16" fill="{shirt}"/>'
        f'<circle cx="32" cy="25" r="9.5" fill="{skin}"/>'
        f'{hat_svg}'
        f'<circle cx="28.5" cy="24" r="1.5" fill="#141414"/><circle cx="35.5" cy="24" r="1.5" fill="#141414"/>'
        f'{glasses_svg}'
        f'<path d="M28.5 29q3.5 3.2 7 0" stroke="#141414" stroke-width="1.8" fill="none" stroke-linecap="round"/>'
        f'</svg>'
    )


AVATARS_SVG = {
    # Camarades
    "Léo": make_avatar("#1d3557", "#52b788", "#2b1d14", "#f2c6a0", hat="cap"),
    "Nadia": make_avatar("#2b2d42", "#ffd166", "#1f130c", "#c68b63", hat="bun"),
    "Sam": make_avatar("#1b263b", "#4ea8de", "#222222", "#d49b72", glasses=True),
    "Inès": make_avatar("#3d2c5e", "#ff758f", "#3a2216", "#f2c6a0", hat="bow"),
    # Friends
    "Maya": make_avatar("#4a154b", "#ff758f", "#1a1110", "#b87a56", hat="bun"),
    "Théo": make_avatar("#1f363d", "#f7e27c", "#4a3219", "#f2c6a0", hat="cap"),
    "Yanis": make_avatar("#232946", "#64dfdf", "#141414", "#c68b63", glasses=True),
    "Zoé": make_avatar("#432818", "#ff9f1c", "#6f1d1b", "#f2c6a0", hat="bow"),
    # Family
    "Tonton Marc": make_avatar("#1b3b48", "#72efdd", "#6c757d", "#d49b72", glasses=True),
    "Mamie Rose": make_avatar("#3c1642", "#f4a261", "#dee2e6", "#f2c6a0", hat="bun"),
    "Chloé": make_avatar("#1d3557", "#90e0ef", "#2b1d14", "#e8b896", hat="bow"),
    "Papa": make_avatar("#2b2d42", "#48cae4", "#343a40", "#c68b63", hat="cap"),
}

GROUPES = {
    "camarades": {
        "titre": "Camarades",
        "etage1_indice": "Décalage César -1 sur 'BDP' -> ?",
        "code1": "ACO",
        "etage2_indice": "1re lettre de chaque mot : '2027 Arrive Vite' -> ?",
        "code2": "AV",
        "mdp_final": "ACO-AV",
        "suspects": [
            ("Léo", "J'étais au tableau à 23h55, personne ne m'a vu toucher au sac."),
            ("Nadia", "J'ai rendu la craie à 23h50 ; Léo avait déjà la carte."),
            ("Sam", "La salle était fermée à 23h52, j'ai la clé."),
            ("Inès", "J'ai noté l'heure : le sac a bougé après minuit."),
        ],
        "coupable": "Léo",
        "charade": "Mon premier indique une supposition, mon second est féminin et mon tout forme ce qui donne sa couleur à la mer.",
        "codes_charade": {"CIEL"},
        "carte_style": "emeraude",
        "carte_bord": "#52b788",
        "carte_message": (
            "Félicitations 🎉 si tu es arrivé(e) à la fin du jeu c'est que tu es doué(e) pour les "
            "devinettes et que tu as un certain sens de la logique...ou pas ? Bref. Indrazin tenait "
            "à te souhaiter ses meilleurs vœux pour l'année 2027 et a souhaité le faire par un jeu, "
            "celui auquel tu viens de prendre part. En espérant que tu te sois bien amusé(e), entre "
            "dans cette nouvelle année plein de bonnes résolutions et avec la protection, que DIEU te "
            "garde et Happy New Year 🪄❤️."
        ),
    },
    "amis": {
        "titre": "Friends",
        "etage1_indice": "Inverser '102' -> ?",
        "code1": "201",
        "etage2_indice": "Initiales de 'Zéro Stress' -> ?",
        "code2": "ZS",
        "mdp_final": "201-ZS",
        "suspects": [
            ("Maya", "J'ai gardé l'appareil photo toute la soirée."),
            ("Théo", "Maya a posé l'appareil sur le buffet avant le compte à rebours."),
            ("Yanis", "Je n'ai pas quitté le balcon de 23h45 à 00h10."),
            ("Zoé", "Quelqu'un a caché la carte dans l'étui photo."),
        ],
        "coupable": "Maya",
        "charade": "Mon premier est à l'état initial, mon second est un chiffre qui change chaque année pour chacun et mon tout forme une masse blanche le jour et grise la nuit.",
        "codes_charade": {"NUAGE", "NUAGES"},
        "carte_style": "rubis-paillettes",
        "carte_bord": "#ff758f",
        "carte_message": (
            "CONGRATULATIONS 👏🏼🎉 !!\n"
            "Tu es arrivé(e) à la fin de la partie, tu t'es bien marré (e) ? Moi je me suis bien "
            "amusée à te faire la surprise et j'espère qu'elle t'a plu ✨. Ceci est un message que "
            "j'écris (litteraly) pour te dire merci 🙏🏼 d'être mon ami(e) et une personne que je porte "
            "spécialement dans mon cœur ❤️. Je souhaite que cette nouvelle année te fasse voir le "
            "meilleur de toi et du monde qui t'entoure, de combler tes lacunes et d'avancer avec "
            "droiture et la conviction que ce que tu fais est et soit sincère et juste🤧✨. Sois "
            "béni(e), toi et ta famille et que cette nouvelle année te garde plein de bonheur au nom "
            "de Jésus-Christ Amen. Ça peut ne pas être ta prière mais sache que c'est mon vœux pour "
            "toi et il est sincère ❤️‍🩹 so HAPPY NEW YEAR TO YOU 🎀!!"
        ),
    },
    "famille": {
        "titre": "Family",
        "etage1_indice": "Somme des chiffres de 2027 -> ?",
        "code1": "11",
        "etage2_indice": "Premières lettres de 'Joie Pure' -> ?",
        "code2": "JP",
        "mdp_final": "11-JP",
        "suspects": [
            ("Tonton Marc", "J'ai rangé les assiettes avant le dessert."),
            ("Mamie Rose", "Le plateau n'a pas bougé de la table basse."),
            ("Chloé", "Tonton Marc est revenu au buffet juste après minuit."),
            ("Papa", "J'ai vérifié le tiroir à couverts, il était vide."),
        ],
        "coupable": "Tonton Marc",
        "charade": "Mon premier est une conjonction, mon second reçoit des couleurs et mon tout forme un astre.",
        "codes_charade": {"ETOILE"},
        "carte_style": "saphir-paillettes",
        "carte_bord": "#72efdd",
        "carte_message": (
            "GREAT ! TU Y ES !!🎉🎉🎉\n"
            "Vu que tu fais partie de la famille tu es intelligent ça ne devait pas te dépasser "
            "🙂‍↔️😏. Ceci est un message personnalisé de la part de Josuée pour toi❤️ toi qui as su "
            "être là quand ça n'allait pas, quand je ne pouvais rien dire à personne, quand j'avais "
            "mal, quand j'avais peur tu étais là 🤧. Mes meilleurs fous rires et les plus grandes "
            "colères étaient à la maison mais ce qui est sûr c'est que c'est l'endroit où je me suis "
            "toujours sentie à l'aise, heureuse, comblée et ce grâce à toi, grâce à vous tous qui "
            "remplissez les yeux et ma mémoire tous les jours 🥹 sinon comment expliquer que ce n'est "
            "qu'à la maison que je vis la vie du poulet ?🤣. Grâce à toi, à vous je découvre tous "
            "les jours que je ne suis jamais seule car le Saint-Esprit de DIEU, l'Éternel lui-même "
            "et son fils JÉSUS-CHRIST est notre rempart, notre pilier et le guide de nos vies "
            "🎀❤️‍🩹. Alors même si c'est parfois difficile, compliqué ou même inexplicable, toi et "
            "moi, nous tous, faisons lui confiance encore une fois en 2027 et ressemblons nous de "
            "nouveau en décembre 2027 pour préparer les vœux de 2028 et ce des années suivantes "
            "encore longtemps au nom de Jésus-Christ 🙏🏼. Pour cette nouvelle année, je prie que ta "
            "vie soit pleine de belles et bonnes choses et que surtout, jamais le Seigneur ne nous "
            "laisse mais soit toujours avec nous dès maintenant et pour toujours au nom de Jésus ! "
            "Bonne année à toi, que le Seigneur nous bénisse 💖🪄."
        ),
    },
}

HTML = """
<!doctype html><html lang="fr"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ g.titre }} — 2027</title>
<style>
  :root{--gold1:#f7e27c;--gold2:#c9971a;--gold3:#6e4b06;--ink:#1b1404}
  *{box-sizing:border-box}
  body{
    margin:0;min-height:100vh;padding:24px 14px;font-family:system-ui,sans-serif;color:var(--ink);
    background:
      radial-gradient(circle at 15% 20%, rgba(255,255,255,.65) 0 2px, transparent 3px),
      radial-gradient(circle at 80% 15%, rgba(255,248,210,.8) 0 2.5px, transparent 4px),
      radial-gradient(circle at 35% 75%, rgba(255,255,255,.55) 0 1.8px, transparent 3px),
      radial-gradient(circle at 90% 70%, rgba(255,236,160,.7) 0 2px, transparent 3.5px),
      linear-gradient(135deg, var(--gold3) 0%, var(--gold2) 38%, var(--gold1) 55%, var(--gold2) 82%, var(--gold3) 100%);
    background-size:200px 200px, 240px 240px, 180px 180px, 220px 220px, 100% 100%;
    animation:paillettes 8s linear infinite;
  }
  @keyframes paillettes{
    0%{background-position:0 0,0 0,0 0,0 0,0 0}
    100%{background-position:200px 400px,-240px 280px,180px -220px,-220px 240px,0 0}
  }
  @keyframes gemSparkle{
    0%{background-position:0 0, 20px 40px, -30px 15px, 0 0}
    100%{background-position:160px -120px, -140px 180px, 120px 140px, 0 0}
  }
  .wrap{max-width:720px;margin:0 auto;position:relative;z-index:2}
  .card{
    background:rgba(16,18,32,.93);color:#f8f6ef;border:2px solid var(--gold1);
    border-radius:18px;padding:22px;box-shadow:0 16px 40px rgba(0,0,0,.35)
  }
  .alert-red{
    background:#5c0d16;border:2px solid #ff4d6d;color:#ffd6de;
    padding:14px;border-radius:12px;font-weight:700;margin:12px 0;
    animation:pulse 1s infinite alternate
  }
  @keyframes pulse{from{box-shadow:0 0 0 rgba(255,77,109,0)}to{box-shadow:0 0 18px rgba(255,77,109,.75)}}
  .timer{font-size:1.3rem;font-weight:800;color:#ff8fa3;margin:8px 0}
  input[type=text],input:not([type=radio]){
    padding:10px 12px;border-radius:9px;border:1px solid var(--gold2);
    background:#0d1020;color:#fff;font-size:1rem;width:100%;margin:6px 0 12px
  }
  button,.btn{
    display:inline-block;padding:10px 16px;border-radius:10px;border:0;text-decoration:none;
    background:linear-gradient(180deg,var(--gold1),var(--gold2));color:#1b1404;font-weight:800;cursor:pointer
  }
  .btn-ghost{background:transparent;color:var(--gold1);border:1px solid var(--gold1);margin-right:8px;margin-top:8px}
  .suspect-grid{display:grid;grid-template-columns:1fr;gap:12px;margin:12px 0}
  @media(min-width:580px){.suspect-grid{grid-template-columns:1fr 1fr}}
  .suspect-card{
    display:flex;gap:10px;align-items:flex-start;
    background:#171f38;border:1px solid #334375;border-radius:14px;padding:12px;cursor:pointer
  }
  .suspect-card:has(input:checked){border-color:#f7e27c;box-shadow:0 0 0 2px rgba(247,226,124,.35)}
  .suspect-card input{margin-top:18px;accent-color:#f7e27c}
  .bubble{
    position:relative;background:#fff8e7;color:#1b1404;
    border-radius:12px;padding:9px 11px;font-size:.92rem;line-height:1.35;margin-top:6px
  }
  .bubble::before{
    content:"";position:absolute;left:-7px;top:10px;
    border-width:6px 7px 6px 0;border-style:solid;
    border-color:transparent #fff8e7 transparent transparent
  }
  .carte-finale{
    margin-top:16px;padding:20px;border-radius:14px;
    border:2px solid {{ g.carte_bord }};color:#fff;
    box-shadow:0 10px 28px rgba(0,0,0,.35)
  }
  .carte-finale p{white-space:pre-line;line-height:1.55;margin:0}
  .carte-emeraude{
    background:linear-gradient(145deg, #0b3b29 0%, #146c43 55%, #198754 100%);
  }
  .carte-rubis-paillettes{
    background:
      radial-gradient(circle at 18% 25%, rgba(255,255,255,.85) 0 1.8px, transparent 3px),
      radial-gradient(circle at 72% 35%, rgba(255,214,224,.9) 0 2.2px, transparent 3.5px),
      radial-gradient(circle at 42% 82%, rgba(255,240,245,.8) 0 1.6px, transparent 3px),
      linear-gradient(145deg, #4a071d 0%, #9b1138 52%, #d62856 100%);
    background-size:120px 120px, 160px 160px, 140px 140px, 100% 100%;
    animation:gemSparkle 5s linear infinite;
  }
  .carte-saphir-paillettes{
    background:
      radial-gradient(circle at 22% 30%, rgba(255,255,255,.85) 0 1.8px, transparent 3px),
      radial-gradient(circle at 78% 22%, rgba(190,235,255,.9) 0 2.2px, transparent 3.5px),
      radial-gradient(circle at 52% 78%, rgba(235,250,255,.8) 0 1.6px, transparent 3px),
      linear-gradient(145deg, #081c45 0%, #0f4c81 52%, #1d70b8 100%);
    background-size:120px 120px, 160px 160px, 140px 140px, 100% 100%;
    animation:gemSparkle 5s linear infinite;
  }
  .err{color:#ff8a8a;margin-top:10px;font-weight:600}
  canvas#fw{position:fixed;inset:0;pointer-events:none;z-index:1}
</style>
<canvas id="fw"></canvas>
<div class="wrap">
  <div class="card">
    <h2>{{ g.titre }}</h2>
    {% if step == 0 %}
      <form method="post">
        <label>Ton pseudo :</label>
        <input name="pseudo" required placeholder="ex: indrazin">
        <button type="submit">Commencer l'enquête</button>
      </form>
    {% elif step == 1 %}
      <p><b>Étage 1 — Cadenas :</b> {{ g.etage1_indice }}</p>
      <form method="post"><input name="code" required><button>Valider</button></form>
    {% elif step == 2 %}
      <p><b>Étage 2 — Fragment :</b> {{ g.etage2_indice }}</p>
      <form method="post"><input name="code" required><button>Valider</button></form>
    {% elif step == 3 %}
      <p><b>Étage 3 — Dépositions :</b> assemble le MDP (<code>{{ g.code1 }}-{{ g.code2 }}</code>) et désigne le coupable.</p>
      <form method="post">
        <div class="suspect-grid">
          {% for nom, depo in g.suspects %}
            <label class="suspect-card">
              <input type="radio" name="suspect" value="{{ nom }}" required>
              <div>
                <div style="display:flex;align-items:center;gap:8px">
                  {{ avatars.get(nom, "") | safe }}
                  <b>{{ nom }}</b>
                </div>
                <div class="bubble">{{ depo }}</div>
              </div>
            </label>
          {% endfor %}
        </div>
        <input name="mdp" placeholder="MDP final" required>
        <button>Appréhender le suspect</button>
      </form>
    {% elif step == 4 %}
      <div class="alert-red">
        Attention le suspect a été appréhendé mais la carte a un système d'autodestruction !! Trouvez l'ultime code et débloquez la carte avant l'explosion
      </div>
      <div class="timer">Temps restant : <span id="sec">{{ restant }}</span>s</div>
      <p><b>Charade finale :</b> {{ g.charade }}</p>
      <form method="post" id="charadeForm">
        <input name="code_charade" id="codeInput" placeholder="Entre l'ultime code" required>
        <button type="submit">Désamorcer et ouvrir</button>
      </form>
      <script>
        let t = {{ restant }};
        const el = document.getElementById("sec");
        const inp = document.getElementById("codeInput");
        const iv = setInterval(() => {
          t -= 1;
          el.textContent = Math.max(0, t);
          if (t <= 0) {
            clearInterval(iv);
            inp.value = "__TIMEOUT__";
            document.getElementById("charadeForm").submit();
          }
        }, 1000);
      </script>
    {% else %}
      <h3>Bonne année 2027, {{ pseudo }} !</h3>
      {% if bonus %}<p>⭐ Bonus <b>indrazin</b> activé : étoile d'or de la nouvelle année.</p>{% endif %}
      {% if desamorce %}
        <p>✅ Ultime code validé à temps ! La carte est sauve.</p>
      {% else %}
        <p class="err">💥 Temps écoulé : la carte a explosé en confettis, mais voici quand même ta révélation !</p>
      {% endif %}
      <div class="carte-finale carte-{{ g.carte_style }}">
        <p>{{ g.carte_message }}</p>
      </div>
      <script>
        const c = document.getElementById("fw"), ctx = c.getContext("2d");
        const resize = () => { c.width = innerWidth; c.height = innerHeight; };
        resize(); addEventListener("resize", resize);
        const modeExplosion = {{ "false" if desamorce else "true" }};
        const parts = Array.from({length: modeExplosion ? 180 : 110}, () => ({
          x: modeExplosion ? c.width/2 : Math.random()*c.width,
          y: modeExplosion ? c.height/2 : Math.random()*c.height*0.6,
          vx: (Math.random()-0.5)*(modeExplosion ? 14 : 6),
          vy: (Math.random()-0.5)*(modeExplosion ? 14 : 6) - (modeExplosion ? 2 : 0),
          col: ["#ffd166","#ef476f","#06d6a0","#118ab2","#ffffff"][Math.floor(Math.random()*5)],
          life: 90 + Math.random()*50
        }));
        (function loop(){
          ctx.clearRect(0,0,c.width,c.height);
          for (const p of parts){
            if (p.life-- <= 0) continue;
            p.x += p.vx; p.y += p.vy; p.vy += 0.12;
            ctx.fillStyle = p.col;
            ctx.fillRect(p.x, p.y, 6, 6);
          }
          requestAnimationFrame(loop);
        })();
      </script>
    {% endif %}
    {% if err %}<div class="err">{{ err }}</div>{% endif %}
    <div style="margin-top:16px">
      <a class="btn btn-ghost" href="{{ url_for('recommencer', groupe=groupe) }}">Recommencer le jeu</a>
      <a class="btn btn-ghost" href="{{ url_for('index') }}">Autres groupes</a>
    </div>
  </div>
</div>
"""

@app.route("/")
def index():
    links = "".join(
        f'<li><a class="btn btn-ghost" href="{url_for("enquete", groupe=k)}">{v["titre"]}</a></li>'
        for k, v in GROUPES.items()
    )
    return (
        '<!doctype html><html lang="fr"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>Enquêtes 2027</title><body style="font-family:system-ui,sans-serif;background:#121524;color:#fff;padding:28px">'
        f'<h2>Enquêtes 2027</h2><ul style="list-style:none;padding:0">{links}</ul></body></html>'
    )

@app.route("/recommencer/<groupe>")
def recommencer(groupe):
    for k in (f"step_{groupe}", f"pseudo_{groupe}", f"deadline_{groupe}", f"desamorce_{groupe}"):
        session.pop(k, None)
    return redirect(url_for("enquete", groupe=groupe))

@app.route("/enquete/<groupe>", methods=["GET", "POST"])
def enquete(groupe):
    if groupe not in GROUPES:
        return "Groupe inconnu", 404
    g = GROUPES[groupe]
    st = session.get(f"step_{groupe}", 0)
    err = None

    if request.method == "POST":
        if st == 0:
            session[f"pseudo_{groupe}"] = request.form["pseudo"].strip()
            session[f"step_{groupe}"] = 1
        elif st == 1:
            if normaliser_code(request.form["code"]) == normaliser_code(g["code1"]):
                session[f"step_{groupe}"] = 2
            else:
                err = "Code 1 incorrect."
        elif st == 2:
            if normaliser_code(request.form["code"]) == normaliser_code(g["code2"]):
                session[f"step_{groupe}"] = 3
            else:
                err = "Code 2 incorrect."
        elif st == 3:
            if normaliser_code(request.form["mdp"]) == normaliser_code(g["mdp_final"]) and request.form["suspect"] == g["coupable"]:
                session[f"step_{groupe}"] = 4
                session[f"deadline_{groupe}"] = time.time() + DUREE_CHARADE
            else:
                err = "MDP ou suspect incorrect — relis les dépositions."
        elif st == 4:
            val = normaliser_code(request.form.get("code_charade", ""))
            codes_acceptes = {normaliser_code(c) for c in g["codes_charade"]}
            temps_ok = time.time() <= session.get(f"deadline_{groupe}", 0) + 1.5
            session[f"desamorce_{groupe}"] = (val in codes_acceptes and temps_ok)
            session[f"step_{groupe}"] = 5
        if not err:
            return redirect(url_for("enquete", groupe=groupe))

    pseudo = session.get(f"pseudo_{groupe}", "")
    bonus = pseudo.lower() == "indrazin"
    restant = max(0, int(session.get(f"deadline_{groupe}", time.time()) - time.time()))
    desamorce = bool(session.get(f"desamorce_{groupe}", False))
    return render_template_string(
        HTML, g=g, groupe=groupe, avatars=AVATARS_SVG, step=st, err=err,
        pseudo=pseudo, bonus=bonus, restant=restant, desamorce=desamorce
    )

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
