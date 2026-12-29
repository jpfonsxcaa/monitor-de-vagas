from monitor import analisar
F = lambda d: analisar("Auxiliar", d)
casos = [("Desejável formação técnica em mineração",0,"Desejável"),
 ("Obrigatório possuir formação técnica em mineração",0,"Obrigatória"),
 ("Cursando Técnico em Mineração",0,"Em andamento aceito"),
 ("Técnico em Mineração completo ou em andamento",0,"Em andamento aceito"),
 ("Curso técnico em mineração será um diferencial",0,"Desejável"),
 ("Diferenciais:\nCurso técnico em mineração",0,"Desejável"),
 ("Requisitos:\nTécnico em Mineração completo",0,"Obrigatória"),
 ("Experiência mínima de 2 anos",1,"Obrigatória"),
 ("Experiência em mineração será um diferencial",1,"Desejável"),
 ("Não é necessária experiência",1,"Sem experiência necessária")]
erros = [(t,F(t)[i],e) for t,i,e in casos if F(t)[i]!=e]
assert not erros, erros
print(f"{len(casos)} casos de interpretação OK")
