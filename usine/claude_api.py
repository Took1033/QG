"""Appels à l'API Claude (clé ANTHROPIC_API_KEY en secret GitHub, jamais dans le code)."""
import base64, json, os, re, urllib.request

MODELE = os.environ.get("CLAUDE_MODELE", "claude-sonnet-5-5")

def appel(messages, systeme="", max_tokens=4000):
    corps = {"model": MODELE, "max_tokens": max_tokens, "messages": messages}
    if systeme: corps["system"] = systeme
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(corps).encode(),
        headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
                 "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        rep = json.load(r)
    return "".join(b.get("text", "") for b in rep["content"] if b["type"] == "text")

def json_de(texte):
    m = re.search(r"```(?:json)?\s*(.*?)```", texte, re.S)
    return json.loads(m.group(1) if m else texte[texte.find("{"): texte.rfind("}") + 1])

def image_bloc(chemin):
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
            "data": base64.b64encode(open(chemin, "rb").read()).decode()}}
