# Formulários de entrega — 3R Materiais

Dois formulários de página única, publicados pelo GitHub Pages a partir da branch `main`.
Este repositório é público: não escreva aqui senha, token, dado de cliente nem nome de funcionário além do que já aparece no formulário.

| | Pátio (saída de material) | Motoristas (entrega no cliente) |
|---|---|---|
| Arquivo | `index.html` | `motoristas/index.html` |
| Endereço | `https://rgo-98.github.io/formul-rio_3r/` | `https://rgo-98.github.io/formul-rio_3r/motoristas/` |
| Apps Script | "3R Entregas" (código não está neste repositório) | "3R Motoristas" (cópia em `motoristas/Codigo.gs`) |
| Pasta no Drive | `ARQUIVOS / Automação / Entregas 3R - Fotos` | `ARQUIVOS / Automação / Entregas Motoristas - Fotos / ano / mês / entrega` |
| Planilha | "Entregas 3R" | "Entregas Motoristas 3R", uma aba por mês |
| E-mail ao financeiro | Sim | Não |

## Regras que não podem ser quebradas

1. **Nunca publicar sem aprovação.** Toda alteração de página vai primeiro como arquivo HTML para o Rodrigo testar. `git push` na `main` só depois do "pode publicar" dele. Push na `main` é publicação imediata.
2. **O repositório fica público.** No plano gratuito, tornar privado derruba o site.
3. **Não alterar `SCRIPT_URL`** em nenhum dos dois arquivos, a não ser que o Rodrigo passe um endereço novo.
4. **Só a conta Google da empresa** (a do financeiro) para Drive, planilhas e Apps Script. Nada na conta pessoal.
5. **Não apagar dados** (pastas, fotos, linhas de planilha), nem os de teste. Avisar o Rodrigo e deixar que ele apague.
6. **Sem emojis nos e-mails** gerados pelos scripts: o Gmail corporativo mostra `????`.
7. **Não mudar visual nem regra de negócio** sem pedido explícito. Obrigatórios hoje: cliente e nota (motoristas); o motorista é opcional.

## Como o envio funciona

- O celular reduz as fotos (1280 px, JPEG 0,75; até 10 no formulário dos motoristas) e envia tudo em um `fetch` com `mode: 'no-cors'`. A resposta desse envio não pode ser lida; não tente trocar por CORS.
- Motoristas: a página gera um `id` por envio e depois consulta `?confirma=<id>&callback=cb` com `credentials: 'omit'` até receber `ok`. Sem `omit`, celulares com duas contas Google logadas recebem erro 404. Repetir o envio com o mesmo `id` não duplica.
- Os nomes dos campos enviados precisam bater com o que o script lê (`cliente`, `nota`, `motorista`, `observacao`, `fotos`, `id` nos motoristas; `cliente`, `pedido`, `observacao`, `fotos` no pátio). Nome diferente falha em silêncio: o formulário mostra sucesso e nada é gravado.
- Nomes de pasta no Drive usam hífen comum. Travessão cria pasta duplicada.

## Alterar o Apps Script

O código roda no Google, não aqui. Depois de editar no editor do Apps Script: Implantar → Gerenciar implantações → lápis → Nova versão. Só assim o endereço continua o mesmo. Atualize a cópia em `motoristas/Codigo.gs` na mesma mudança.

## Cuidados ao editar os HTML

- Cada arquivo tem cerca de 100 KB porque a logo, o ícone da aba e as fontes estão embutidos em base64. Não abra o arquivo inteiro: procure o trecho com busca e edite só ele.
- Logo e ícone ficam embutidos (arquivo externo já falhou em produção). O ícone é PNG 64×64 com fundo transparente.
- As fontes (Oswald e Source Sans 3) estão embutidas e recortadas para os pesos declarados no `@font-face`. Usar um peso fora dessa faixa exige regerar a fonte. Não voltar para o Google Fonts: dobra o tempo de carregamento.
- Lista de motoristas: as `<option>` de `#motoristaSel` em `motoristas/index.html`. Ao mudar a lista, mude também `MOTORISTAS` em `ferramentas/testar.py`.

## Testar antes de entregar

```
python3 ferramentas/testar.py            # compara com a versão publicada (HEAD)
python3 ferramentas/testar.py --base REF # compara com outra versão
```

Faz a checagem dos arquivos, um envio completo em celular simulado com o Google simulado (nada chega ao Drive real) e a comparação visual pixel a pixel. Precisa de `playwright` e `pillow`. O teste não substitui o teste do Rodrigo no celular: ele não alcança o Apps Script nem o Drive de verdade.

Versões antigas que ainda usavam Google Fonts aparecem com altura diferente na comparação, porque o teste bloqueia tudo que é externo.
