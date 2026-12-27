#!/usr/bin/env python3
"""Manifesto de assets do vídeo: liga cada menção (palavra falada) a uma imagem, sua fonte e seu tempo em tela.

Rode da raiz do projeto de vídeo (a pasta que tem refs/). Tudo fica em refs/assets.json (fora do git).

  locate   acha a palavra/frase na transcrição por palavra e mostra índices e tempos
  pick     promove um candidato de refs/cand/<pasta>/ para o manifesto (copia para refs/logos ou refs/img)
  approve / reject <id>   decisão do usuário no storyboard
  list     tabela do manifesto
  fontes   regenera o bloco "assets" de refs/fontes.md e imprime os créditos para a legenda do post

Exemplos:
  assets_manifest.py locate work/rea01/take_rea_01.words.json "chat gpt"
  assets_manifest.py pick refs/cand/chatgpt-logo 1 --id chatgpt --text ChatGPT --words work/rea01/take_rea_01.words.json --word 12 --confidence alta
  assets_manifest.py pick refs/cand/chatgpt-logo 9 --id chatgpt --text ChatGPT --at 12.4 --until 15 --knockout
"""
import argparse, datetime, json, os, re, shutil, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

REFS = 'refs'
BEGIN, END = '<!-- assets:begin (gerado por assets_manifest.py; não edite aqui) -->', '<!-- assets:end -->'
HOLD = 2.5  # segundos em tela quando não há --until


def norm(s):
    s = unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '', s)


def load(refs):
    p = os.path.join(refs, 'assets.json')
    return json.load(open(p)) if os.path.exists(p) else {'assets': []}


def save(refs, m):
    os.makedirs(refs, exist_ok=True)
    json.dump(m, open(os.path.join(refs, 'assets.json'), 'w'), ensure_ascii=False, indent=2)


def find_words(words, phrase):
    """Ocorrências de `phrase` (1+ palavras, ignora acento/pontuação/espaço: 'chat gpt' acha 'ChatGPT')."""
    target = norm(phrase)
    hits = []
    for i in range(len(words)):
        acc = ''
        for j in range(i, min(i + 6, len(words))):
            acc += norm(words[j]['w'])
            if acc == target:
                hits.append((i, j)); break
            if not target.startswith(acc):
                break
    return hits


def cmd_locate(a):
    words = json.load(open(a.words))
    hits = find_words(words, a.phrase)
    if not hits:
        print('não achei; transcrições erram nomes ("Claude" vira "cloud"): procure uma grafia parecida em', a.words)
        return 1
    for i, j in hits:
        ctx = ' '.join(w['w'] for w in words[max(0, i - 3): j + 4])
        print(f"palavras {i}-{j}  {words[i]['s']:.2f}s → {words[j]['e']:.2f}s   …{ctx}…")


def cmd_pick(a):
    m = load(a.refs)
    meta = json.load(open(os.path.join(a.cand, 'candidates.json')))
    it = next((x for x in meta['items'] if x['n'] == a.n), None)
    if not it:
        sys.exit(f'candidato #{a.n} não existe em {a.cand}')
    # tempo: --at/--until, ou palavra(s) da transcrição
    t_in = t_out = None
    if a.words and a.word:
        words = json.load(open(a.words))
        i, _, j = a.word.partition('-')
        i, j = int(i), int(j or i)
        t_in, t_out = words[i]['s'], words[j]['e']
        t_out = max(t_out, t_in + HOLD)
    if a.at is not None:
        t_in = a.at
        t_out = a.until if a.until is not None else t_in + HOLD
    if a.until is not None:
        t_out = a.until
    kind = meta['kind']
    sub = {'logo': 'logos', 'photo': 'img', 'screenshot': 'prints'}[kind]
    os.makedirs(os.path.join(a.refs, sub), exist_ok=True)
    ext = os.path.splitext(it['file'])[1]
    dest = os.path.join(a.refs, sub, f'{a.id}{ext}')
    note = []
    if a.knockout:
        from validate_asset import open_image, knockout_background
        im, _ = open_image(it['file'])
        dest = os.path.join(a.refs, sub, f'{a.id}.png')
        knockout_background(im).save(dest)
        note.append('fundo sólido removido por flood fill (vazios internos continuam; conferir bordas)')
    else:
        shutil.copy(it['file'], dest)
    entry = {'id': a.id, 'text': a.text or a.id, 'kind': kind, 'file': dest, 'confidence': a.confidence,
             't_in': round(t_in, 3) if t_in is not None else None, 't_out': round(t_out, 3) if t_out is not None else None,
             'source_url': it['imageUrl'], 'source_page': it['source_page'], 'domain': it['domain'],
             'license': it['license'], 'author': it['author'], 'retrieved': datetime.date.today().isoformat(),
             'validation': {'verdict': it['validation']['verdict'], 'flags': it['validation']['flags']},
             'notes': note + ([a.note] if a.note else []), 'status': 'pendente'}
    m['assets'] = [x for x in m['assets'] if x['id'] != a.id] + [entry]
    m['assets'].sort(key=lambda x: (x['t_in'] is None, x['t_in'] or 0))
    save(a.refs, m)
    tt = f"{entry['t_in']}s→{entry['t_out']}s" if entry['t_in'] is not None else 'sem tempo (use --at ou --word)'
    print(f"ok  {a.id}: {dest}  [{tt}]  fonte {it['domain']}  status pendente")


def cmd_status(a, status):
    m = load(a.refs)
    e = next((x for x in m['assets'] if x['id'] == a.id), None)
    if not e:
        sys.exit(f'id {a.id} não está no manifesto')
    e['status'] = status
    save(a.refs, m)
    print(f'{a.id}: {status}')


def cmd_list(a):
    m = load(a.refs)
    if not m['assets']:
        print('manifesto vazio'); return
    print(f"{'id':16} {'tipo':10} {'tempo':14} {'conf.':6} {'status':9} fonte")
    for e in m['assets']:
        tt = f"{e['t_in']:.1f}-{e['t_out']:.1f}s" if e['t_in'] is not None else '—'
        print(f"{e['id']:16} {e['kind']:10} {tt:14} {e['confidence']:6} {e['status']:9} {e['domain']}")


def cmd_fontes(a):
    m = load(a.refs)
    lines = [BEGIN, '', '## Imagens por menção', '',
             '| id | fala | arquivo | URL da imagem | página | data | licença | autor | status |', '|---|---|---|---|---|---|---|---|---|']
    credits = []
    for e in m['assets']:
        lines.append(f"| {e['id']} | {e['text']} | {e['file']} | {e['source_url']} | {e['source_page'] or ''} | {e['retrieved']} "
                     f"| {e['license']} | {e['author'] or '—'} | {e['status']} |")
        if e['status'] != 'rejeitado' and re.search(r'CC BY', e['license'] or '') and not re.search(r'CC0', e['license']):
            credits.append(f"{e['text']}: {e['author'] or 'autor no Wikimedia'} ({e['license']}) {e['source_page']}")
    lines += ['', END]
    p = os.path.join(a.refs, 'fontes.md')
    old = open(p).read() if os.path.exists(p) else '# Fontes\n\n'
    block = '\n'.join(lines)
    if BEGIN in old and END in old:
        new = re.sub(re.escape(BEGIN) + r'.*?' + re.escape(END), lambda _: block, old, flags=re.S)
    else:
        new = old.rstrip('\n') + '\n\n' + block + '\n'
    open(p, 'w').write(new)
    print(f'{p} atualizado ({len(m["assets"])} imagens)')
    if credits:
        print('\ncréditos obrigatórios para a legenda do post:')
        for c in credits:
            print(' -', c)
    unknown = [e['id'] for e in m['assets'] if e['status'] != 'rejeitado' and 'desconhecida' in (e['license'] or '')]
    if unknown:
        print('\nlicença desconhecida (web aberta; confirme ou troque antes de publicar):', ', '.join(unknown))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--refs', default=REFS)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('locate'); p.add_argument('words'); p.add_argument('phrase')
    p = sub.add_parser('pick')
    p.add_argument('cand'); p.add_argument('n', type=int)
    p.add_argument('--id', required=True); p.add_argument('--text')
    p.add_argument('--words'); p.add_argument('--word', help='índice da palavra ou faixa i-j na transcrição')
    p.add_argument('--at', type=float); p.add_argument('--until', type=float)
    p.add_argument('--confidence', choices=('alta', 'media', 'baixa'), default='media')
    p.add_argument('--knockout', action='store_true'); p.add_argument('--note')
    for n in ('approve', 'reject'):
        p = sub.add_parser(n); p.add_argument('id')
    sub.add_parser('list'); sub.add_parser('fontes')
    a = ap.parse_args()
    r = {'locate': cmd_locate, 'pick': cmd_pick, 'list': cmd_list, 'fontes': cmd_fontes,
         'approve': lambda a: cmd_status(a, 'aprovado'), 'reject': lambda a: cmd_status(a, 'rejeitado')}[a.cmd](a)
    sys.exit(r or 0)


if __name__ == '__main__':
    main()
