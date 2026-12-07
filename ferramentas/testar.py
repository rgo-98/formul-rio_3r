#!/usr/bin/env python3
"""Confere os dois formularios antes de publicar.  Uso:  python3 ferramentas/testar.py [--base REF]

1. Checagem estatica: endereco do Apps Script, logo e icone embutidos, tamanho do arquivo, nada de fora.
2. Envio completo em celular simulado (390 px) com o Google SIMULADO - nada chega ao Drive real.
3. Comparacao visual, pixel a pixel, com a versao publicada (git REF, padrao HEAD).

Precisa de: pip install playwright pillow  (e um Chromium do Playwright).
Sai com codigo 1 se algo falhar. Diferenca visual nao e falha: e listada para ser avaliada.
"""
import asyncio, json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageChops, ImageDraw
from playwright.async_api import async_playwright

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = sys.argv[sys.argv.index('--base') + 1] if '--base' in sys.argv else 'HEAD'
TMP = tempfile.mkdtemp(prefix='teste3r_')
MOTORISTAS = ['João Alessandro', 'Heitor', 'Ronilson', 'Sandrinei']

PAGINAS = {
    'patio': dict(
        arquivo='index.html',
        script='https://script.google.com/macros/s/AKfycbyvIF-BO3_0e89h7d5x9pCmrmKgHr4MSsp-qyCrHst7LjXLwq4_qAszWV5cmn8sG2fv/exec',
        campos={'#clientName': 'Conceição Araújo & Filhos Ltda', '#orderNum': 'NF 123456',
                '#obs': 'Carga completa. Ação: “conferir” ÀÉÍÕÚÇ ãõâêô'},
        fotos='#fileGallery', enviar='#submitBtn', sucesso='.success-title',
        esperado={'cliente': 'Conceição Araújo & Filhos Ltda', 'pedido': 'NF 123456'}, temas=['']),
    'motoristas': dict(
        arquivo='motoristas/index.html',
        script='https://script.google.com/macros/s/AKfycbz2lXIkXljjF4mJUP6A-Iqaos_JlABGXbYI7o2aYj0B4Z20Pifv0Lp-3oKjzOJxzZNsyQ/exec',
        campos={'#cliente': 'Conceição Araújo & Filhos Ltda', '#nota': 'NF 123456',
                '#obs': 'Recebido pelo Sr. João às 14h30. Ação: “conferir” ÀÉÍÕÚÇ ãõâêô'},
        fotos='#fGal', enviar='#enviar', sucesso='#done',
        esperado={'cliente': 'Conceição Araújo & Filhos Ltda', 'nota': 'NF 123456', 'motorista': 'Heitor'},
        temas=['patio', 'escuro']),
}
falhas, avisos = [], []
def ok(msg): print('  ok    ' + msg)
def falha(msg): falhas.append(msg); print('  FALHA ' + msg)
def aviso(msg): avisos.append(msg); print('  aviso ' + msg)


def estatica(nome, p):
    s = open(os.path.join(RAIZ, p['arquivo']), encoding='utf8').read()
    urls = set(re.findall(r'https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec', s))
    (ok if urls == {p['script']} else falha)('endereço do Apps Script ' + ('inalterado' if urls == {p['script']} else 'mudou: %s' % sorted(urls)))
    (ok if "mode: 'no-cors'" in s or 'mode:"no-cors"' in s or "mode:'no-cors'" in s else falha)('envio em modo no-cors')
    (ok if re.search(r'<img[^>]+src="data:image/', s) else falha)('logo embutida no HTML')
    (ok if re.search(r'rel="icon"[^>]+href="data:image/png', s) else falha)('ícone da aba embutido')
    ext = [u for u in re.findall(r'(?:src|href)="(https?://[^"]+)"', s)]
    (ok if not ext else aviso)('nenhum arquivo externo' if not ext else 'arquivos externos (deixam o carregamento lento): %s' % ext)
    kb = len(s.encode()) / 1024
    (ok if kb <= 130 else aviso)('tamanho %.0f KB (limite de atenção: 130 KB)' % kb)
    if nome == 'motoristas':
        falta = [m for m in MOTORISTAS if '<option>%s</option>' % m not in s]
        (ok if not falta and 'value="__outro"' in s else falha)('lista de motoristas completa, com "Outro"' if not falta else 'motorista fora da lista: %s' % falta)


async def nova_pagina(pw, dpr=1):
    b = await pw.chromium.launch()
    c = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=dpr, is_mobile=True, has_touch=True)
    pg = await c.new_page(); posts, erros = [], []
    pg.on('pageerror', lambda e: erros.append(str(e)))
    async def rota(r):            # Google simulado; qualquer outro endereco externo e bloqueado
        u = r.request.url
        if u.startswith('file:') or u.startswith('data:') or u.startswith('blob:'): return await r.continue_()
        if 'script.google.com' not in u: return await r.abort()
        if r.request.method == 'POST':
            posts.append(json.loads(r.request.post_data)); await r.fulfill(status=200, body='{"status":"ok"}')
        else:
            await r.fulfill(status=200, content_type='text/javascript', body='cb({"status":"ok"})', headers={'Access-Control-Allow-Origin': '*'})
    await pg.route('**/*', rota)
    return b, pg, posts, erros


async def preencher(pg, nome, p):
    if nome == 'motoristas': await pg.select_option('#motoristaSel', 'Heitor')
    for sel, v in p['campos'].items(): await pg.fill(sel, v)
    await pg.set_input_files(p['fotos'], [FOTO, FOTO]); await pg.wait_for_timeout(1500)


async def fluxo(pw, nome, p, arq):
    b, pg, posts, erros = await nova_pagina(pw)
    try:
        await pg.goto('file://' + arq)
        if nome == 'motoristas':      # "Outro" sem nome nao pode enviar
            await pg.select_option('#motoristaSel', '__outro'); await pg.fill('#cliente', 'x'); await pg.fill('#nota', '1')
            await pg.click(p['enviar']); await pg.wait_for_timeout(400)
            (ok if not posts else falha)('"Outro" sem nome é barrado')
        await preencher(pg, nome, p); await pg.click(p['enviar'])
        await pg.wait_for_selector(p['sucesso'], state='visible', timeout=20000); ok('tela de sucesso aparece')
        d = posts[-1] if posts else {}
        errado = {k: d.get(k) for k, v in p['esperado'].items() if d.get(k) != v}
        (ok if len(posts) == 1 and not errado else falha)('1 envio com os campos certos' if len(posts) == 1 and not errado else 'envios=%d, campos errados=%s' % (len(posts), errado))
        nf = len(d.get('fotos', []))
        (ok if nf == 2 and all(str(f).startswith('data:image/jpeg') for f in d['fotos']) else falha)('2 fotos enviadas em JPEG (%d KB)' % (sum(len(f) for f in d.get('fotos', [])) // 1024))
        (ok if not erros else falha)('sem erro de JavaScript' if not erros else 'erros de JavaScript: %s' % erros)
    except Exception as e:
        falha('fluxo interrompido: %s' % str(e).split('\n')[0])
    await b.close()


async def capturas(pw, nome, p, arq, pre):
    b, pg, _, _ = await nova_pagina(pw, dpr=3); feitas = []
    for tema in p['temas']:
        await pg.goto('file://' + arq)
        await pg.add_style_tag(content='*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}')
        if tema: await pg.evaluate('t=>{document.body.dataset.tema=t}', tema)
        async def foto(etapa):
            await pg.evaluate('document.fonts.ready'); await pg.wait_for_timeout(300)
            f = os.path.join(TMP, '%s_%s_%s%s.png' % (pre, nome, etapa, tema)); await pg.screenshot(path=f, full_page=True); feitas.append(f)
        await foto('1vazio')
        try: await preencher(pg, nome, p)
        except Exception: pass
        await pg.evaluate('document.activeElement && document.activeElement.blur()'); await foto('2cheio')
        await pg.evaluate("""document.querySelectorAll('body *').forEach(e=>{ if(e.hidden) e.hidden=false;
            if(getComputedStyle(e).display==='none' && !['SCRIPT','STYLE','INPUT','TEMPLATE','OPTION'].includes(e.tagName)) e.style.display='block' })""")
        await foto('3tudo')
    await b.close(); return feitas


def comparar(nome, antes, depois):
    iguais = True
    for fa, fb in zip(antes, depois):
        A, B = Image.open(fa).convert('RGB'), Image.open(fb).convert('RGB'); etapa = os.path.basename(fb).split('_', 2)[2][:-4]
        if A.size != B.size:
            iguais = False; aviso('visual %s: altura mudou de %d para %d px  (%s | %s)' % (etapa, A.size[1] // 3, B.size[1] // 3, fa, fb)); continue
        h = ImageChops.difference(A, B).convert('L').histogram(); dif = sum(h[1:])
        if dif:
            iguais = False
            aviso('visual %s: %d pixels diferentes (%.2f%%), %d com diferença forte  (%s | %s)' % (etapa, dif, 100 * dif / (A.size[0] * A.size[1]), sum(h[64:]), fa, fb))
    if iguais: ok('visual idêntico ao publicado em todos os estados (%d capturas)' % len(depois))


async def main():
    global FOTO
    FOTO = os.path.join(TMP, 'foto.jpg'); im = Image.new('RGB', (1600, 1200), (200, 120, 40)); d = ImageDraw.Draw(im)
    d.rectangle([200, 200, 1400, 1000], fill=(30, 60, 160)); d.ellipse([600, 400, 1000, 800], fill=(240, 240, 240)); im.save(FOTO, quality=85)
    async with async_playwright() as pw:
        for nome, p in PAGINAS.items():
            print('\n== %s (%s)' % (nome, p['arquivo'])); arq = os.path.join(RAIZ, p['arquivo'])
            estatica(nome, p); await fluxo(pw, nome, p, arq)
            r = subprocess.run(['git', '-C', RAIZ, 'show', '%s:%s' % (BASE, p['arquivo'])], capture_output=True)
            if r.returncode: aviso('sem versão %s para comparar o visual' % BASE); continue
            if r.stdout == open(arq, 'rb').read(): ok('arquivo igual ao de %s: nada a comparar no visual' % BASE); continue
            velho = os.path.join(TMP, 'base_%s.html' % nome); open(velho, 'wb').write(r.stdout)
            comparar(nome, await capturas(pw, nome, p, velho, 'antes'), await capturas(pw, nome, p, arq, 'depois'))
    print('\nRESULTADO: %s  (%d falha(s), %d aviso(s))  capturas em %s' % ('REPROVADO' if falhas else 'APROVADO', len(falhas), len(avisos), TMP))
    sys.exit(1 if falhas else 0)

asyncio.run(main())
