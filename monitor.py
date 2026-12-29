#!/usr/bin/env python3
"""Monitor de vagas: coleta, classifica, pontua e avisa. Só biblioteca padrão."""
import json, os, re, html, math, time, smtplib, unicodedata
import urllib.request, urllib.parse
from datetime import datetime, timezone
from email.message import EmailMessage

TERMOS = ["mineração","auxiliar de mina","estágio técnico mineração","beneficiamento","geologia",
 "topografia","laboratório mineral","jovem aprendiz mineração","auxiliar de produção",
 "auxiliar de manutenção","ajudante de mecânico","eletromecânico","estágio industrial",
 "operador industrial","PCM manutenção","Usiminas","ArcelorMittal"]
# Coordenadas aproximadas (centro da cidade)
BASE = (-20.196, -44.421)
CIDADES = {"itatiaiucu":BASE,"itauna":(-20.075,-44.576),"mateus leme":(-19.987,-44.428),
 "igarape":(-20.070,-44.302),"betim":(-19.968,-44.198),"brumadinho":(-20.143,-44.200),
 "belo horizonte":(-19.917,-43.935),"contagem":(-19.932,-44.054),"sarzedo":(-20.035,-44.145),
 "rio manso":(-20.267,-44.309),"congonhas":(-20.500,-43.858),"ouro preto":(-20.385,-43.503),
 "itabirito":(-20.253,-43.801),"nova lima":(-19.986,-43.847),"mariana":(-20.378,-43.416),
 "itabira":(-19.619,-43.227),"conselheiro lafaiete":(-20.660,-43.786),"ouro branco":(-20.521,-43.692),
 "divinopolis":(-20.139,-44.884),"para de minas":(-19.860,-44.608)}

def norm(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii","ignore").decode().lower()

def linhas(texto):
    t = re.sub(r"(?i)<(br|/p|/li|/h\d|/div|/ul)[^>]*>", "\n", texto or "")
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return [p.strip(" -•*\t") for p in re.split(r"\n|;|(?<=[.!?])\s+", t) if p.strip(" -•*\t")]

DESEJ = r"desejave(l|is)|diferencia(l|is)|preferencia|sera um plus|nao obrigatori"
OBRIG = r"obrigatori|indispensavel|necessari|exigid|minim|imprescindivel|requisito|possuir|complet|concluid|diploma|formad"

def analisar(titulo, desc):
    """Lê frase a frase, levando em conta a seção (requisitos x diferenciais)."""
    formacao, experiencia, escol, secao, motivos, bloqueios = [], [], "Não informada", "", [], []
    for frase in linhas(desc):
        f = norm(frase)
        if re.fullmatch(r"(requisitos |qualificacoes )?(e )?(diferenciais|diferencial|desejaveis|desejavel)\s*:?", f):
            secao = "des"; continue
        if len(f) < 50 and re.search(r"requisitos|qualificacoes", f):
            secao = "req"; continue
        if len(f) < 40 and re.search(r"beneficios|atividades|responsabilidades|sobre ", f):
            secao = ""; continue
        desejavel = bool(re.search(DESEJ, f)) or secao == "des"
        obrig = not desejavel and (secao == "req" or bool(re.search(OBRIG, f)))
        andamento = bool(re.search(r"andamento|cursando|matriculad|em curso", f))

        if "ensino medio" in f: escol = "Ensino médio"
        superior = re.search(r"(ensino|curso|nivel|graduacao|formacao)( em)? superior|graduacao|engenharia", f)
        tecnico = re.search(r"(curso|formacao|ensino|nivel|diploma|certificado)( de| em)? tecnic|tecnico (em|de) |formacao tecnica", f)
        if superior and not tecnico and "ensino medio" not in f and re.search(r"cursando|complet|formad|graduad|graduacao em|superior em", f):
            if not desejavel:
                escol = "Superior"; bloqueios.append("Exige ensino superior: " + frase)
            continue
        if re.search(r"\bcrea\b|\bcft\b|registro (profissional|no conselho)", f):
            if obrig: bloqueios.append("Exige registro profissional: " + frase)
        if tecnico:
            if "nao obrigatori" in f or "nao e necessari" in f: formacao.append("Não exigida")
            elif andamento: formacao.append("Em andamento aceito")
            elif desejavel: formacao.append("Desejável")
            elif obrig: formacao.append("Obrigatória")
            else: formacao.append("Não esclarecida")
        if "experienc" in f or "vivencia" in f:
            if re.search(r"(sem|nao (e )?(necessari|exig|precis)\w*( de| ter)?) ?experienc|experiencia nao (e )?(obrigatori|necessari|exigid)", f):
                experiencia.append("Sem experiência necessária")
            elif desejavel: experiencia.append("Desejável")
            elif obrig or re.search(r"\d+ (anos?|meses)|comprovad", f): experiencia.append("Obrigatória")
            else: experiencia.append("Não esclarecida")

    def escolher(v, ordem, padrao):
        return next((o for o in ordem if o in v), padrao)
    form = escolher(formacao, ["Em andamento aceito","Obrigatória","Não exigida","Desejável","Não esclarecida"], "Não informada")
    exp = escolher(experiencia, ["Sem experiência necessária","Obrigatória","Desejável","Não esclarecida"], "Não esclarecida")
    t = norm(titulo)
    if "estagio" in t and form in ("Não informada","Não esclarecida"): form = "Em andamento aceito"
    if form == "Não informada":
        form = "Não esclarecida" if re.search(r"\btecnico\b", t) or not desc else "Não exigida"
    return form, exp, escol, bloqueios

def distancia(cidade):
    c = CIDADES.get(norm(cidade).strip())
    if not c: return None
    la1, lo1, la2, lo2 = map(math.radians, (*BASE, *c))
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return round(12742*math.asin(math.sqrt(h)))  # linha reta

def pontuar(v):
    form, exp, escol, bloq = analisar(v["titulo"], v.get("descricao",""))
    t, km = norm(v["titulo"]), distancia(v.get("cidade",""))
    s, m = 35, []
    def add(n, txt):
        nonlocal s
        s += n; m.append(f"{'+' if n>=0 else ''}{n} {txt}")
    add({"Em andamento aceito":20,"Não exigida":15,"Desejável":15}.get(form,5), "formação: "+form.lower())
    add({"Sem experiência necessária":20,"Desejável":15}.get(exp,6), "experiência: "+exp.lower())
    if re.search(r"estagi|aprendiz|auxiliar|ajudante|trainee|\bjunior\b", t): add(12,"nível inicial")
    if re.search(r"mina|minera|minerio|beneficiamento|geolog|topograf", t): add(10,"área de mineração")
    elif re.search(r"manuten|mecanic|producao|industrial|operac|operador|pcm", t): add(8,"aproveita sua base industrial")
    if km is not None: add(12 if km<=25 else 7 if km<=60 else 0 if km<=100 else -15, f"distância ~{km} km")
    else: add(0,"distância desconhecida")
    teto = 100
    if form=="Obrigatória": bloq.append("Exige curso técnico concluído")
    if re.search(r"senior|\bpleno\b|superviso|coordenad|gerente|engenheir|especialista", t): bloq.append("Cargo acima do nível inicial")
    if bloq: teto = 20
    elif exp=="Obrigatória": teto = 35; m.append("experiência obrigatória limita a nota")
    if not v.get("descricao"):
        teto = min(teto, 70); m.append("sem requisitos lidos: nota limitada até conferir o anúncio")
    s = max        if not re.search(r"mina|minera|minerio|beneficiamento|geolog|topograf|manuten|mecanic|producao|industrial|operac|operador|pcm", t):
        teto = min(teto, 70); m.append("fora de mineração e indústria: nota limitada"), min(s, teto))
    verificar = not bloq and (exp=="Não esclarecida" or form=="Não esclarecida")
    v.update(formacao=form, experiencia=exp, escolaridade=escol, km=km, pontos=s,
             motivos=bloq+m, verificar=verificar,
             nivel="Alta" if s>=75 else "Moderada" if s>=50 else "Baixa")
    return v

def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent":"monitor-vagas-pessoal/1.0","Accept":"application/json"})
    with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)

# ---- Fontes: cada uma devolve uma lista de vagas. Para adicionar outra, inclua em FONTES. ----
def fonte_gupy():
    for termo in TERMOS:
        q = urllib.parse.urlencode({"jobName":termo,"state":"Minas Gerais","limit":100,"offset":0})
        for j in get_json("https://portal.gupy.io/api/job-search/jobs?"+q)["data"]:
            yield dict(id=f"gupy-{j['id']}", titulo=j.get("name",""), empresa=j.get("careerPageName",""),
                cidade=j.get("city",""), url=j.get("jobUrl",""), descricao=j.get("description",""),
                publicada=j.get("publishedDate"), prazo=j.get("applicationDeadline"),
                modalidade=j.get("workplaceType",""), salario=None, fonte="Gupy")
        time.sleep(1)

def fonte_adzuna():
    i, k = os.getenv("ADZUNA_APP_ID"), os.getenv("ADZUNA_APP_KEY")
    if not (i and k): raise RuntimeError("não configurada (faltam as chaves)")
    for termo in TERMOS[:8]:
        q = urllib.parse.urlencode({"app_id":i,"app_key":k,"what":termo,"where":"Minas Gerais","results_per_page":50})
        for j in get_json("https://api.adzuna.com/v1/api/jobs/br/search/1?"+q)["results"]:
            area = j.get("location",{}).get("area",[])
            yield dict(id=f"adzuna-{j['id']}", titulo=re.sub("<[^>]+>","",j["title"]),
                empresa=j.get("company",{}).get("display_name",""), cidade=area[-1] if area else "",
                url=j["redirect_url"], descricao=j.get("description",""), publicada=j.get("created"),
                prazo=None, modalidade="", salario=j.get("salary_min"), fonte="Adzuna")

def fonte_manual():
    with open("docs/manual.json", encoding="utf-8") as f:
        for v in json.load(f): yield dict(v, fonte="Cadastro manual")

FONTES = {"Gupy":fonte_gupy, "Adzuna":fonte_adzuna, "Manual":fonte_manual}

def avisar(novas):
    if not novas: return
    txt = "Novas vagas de alta compatibilidade:\n\n" + "\n\n".join(
        f"{v['pontos']}% {v['titulo']} - {v['empresa']} ({v['cidade']})\n{v['url']}" for v in novas[:10])
    tk, chat = os.getenv("TELEGRAM_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    enviado = False
    if tk and chat:
        urllib.request.urlopen(f"https://api.telegram.org/bot{tk}/sendMessage",
            urllib.parse.urlencode({"chat_id":chat,"text":txt[:4000]}).encode(), timeout=30)
        enviado = True
    u, p = os.getenv("EMAIL_USER"), os.getenv("EMAIL_PASS")
    if u and p:
        e = EmailMessage(); e["From"]=e["To"]=u; e["Subject"]="Vagas novas para você"; e.set_content(txt)
        with smtplib.SMTP_SSL("smtp.gmail.com",465) as s: s.login(u,p); s.send_message(e)
        enviado = True
    if not enviado: raise RuntimeError("nenhum canal configurado")

def main():
    agora = datetime.now(timezone.utc).isoformat()
    try:
        with open("docs/data.json", encoding="utf-8") as f: antigo = {v["id"]:v for v in json.load(f)["vagas"]}
    except FileNotFoundError: antigo = {}
    vistas, status = {}, {}
    for nome, fonte in FONTES.items():
        try:
            n = 0
            for v in fonte():
                v = pontuar(v)
                if v["km"] is None and v["fonte"]!="Cadastro manual" and v["modalidade"]!="remote": continue
                if v["km"] is not None and v["km"]>150: continue
                vistas[v["id"]] = v; n += 1
            status[nome] = f"ok ({n} resultados)"
        except Exception as e:
            status[nome] = f"falhou: {e}"
    for i, v in vistas.items():
        ant = antigo.get(i, {})
        v.update(vista_em=ant.get("vista_em",agora), avisada=ant.get("avisada",False), ativa=True)
    for i, v in antigo.items():
        if i not in vistas: vistas[i] = dict(v, ativa=False)  # histórico
    novas = sorted([v for v in vistas.values() if v["ativa"] and v["nivel"]=="Alta" and not v["avisada"]],
                   key=lambda v:-v["pontos"])
    try:
        avisar(novas)
        for v in novas[:10]: v["avisada"] = True
    except Exception as e: status["Avisos"] = str(e)
    with open("docs/data.json","w",encoding="utf-8") as f:
        json.dump({"atualizado":agora,"fontes":status,"vagas":list(vistas.values())}, f, ensure_ascii=False)
    print(status)

if __name__ == "__main__": main()
