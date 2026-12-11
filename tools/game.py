#!/usr/bin/env python3
"""A Fazenda do Saci: the game (the places, the things, the puzzles, the texts in Portuguese).

Compiled by tools/compile.py; played in Python by tools/sim.py. The positions of the things come
from the pictures (tools/art.py: art.L, art.FLOOR). The solution is in README.md and in
tools/sim.py (WALKTHROUGH).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from script import *  # noqa: E402,F401,F403
import art  # noqa: E402

LAY = art.layout()

# the rooms: (key, name)
PLACES = [
    ('porteira', 'Porteira'), ('terreiro', 'Terreiro'), ('varanda', 'Varanda'), ('sala', 'Sala'),
    ('cozinha', 'Cozinha'), ('escritorio', 'Escritório'), ('corredor', 'Corredor'),
    ('sotao', 'Sótão'), ('quintal', 'Quintal'), ('curral', 'Curral'), ('paiol', 'Paiol'),
    ('pasto', 'Pasto'), ('estrada', 'Estrada do morro'), ('capela', 'Capela'),
    ('rio', 'Beira do rio'), ('moinho', 'Moinho'), ('orla', 'Orla da mata'),
    ('trilha', 'Trilha'), ('grota', 'Grota'), ('mata', 'Mata funda'),
]

LEFT, RIGHT = 1, 35         # where a hero stands coming in from the left, from the right


def col(box):
    """The hero's column to stand before a thing (its middle)."""
    x0, x1 = box[0], box[1]
    c = round((x0 + x1) * 2 / 2 / 7) - 1
    return max(0, min(37, c))


def build():
    g = Game()
    for key, color in (('voce', 'W'), ('lucia', 'G'), ('zefa', 'C'), ('tiao', 'B'),
                       ('saci', 'R'), ('curupira', 'G'), ('rosa', 'C'), ('grileiro', 'B'),
                       ('narra', 'W')):
        g.speaker(key, color)

    # --- the things you can carry ------------------------------------------------------------
    for key, name in (
            ('fosforos', 'fósforos'), ('pao', 'pão de queijo'), ('lampiao', 'lampião'),
            ('lampiao_aceso', 'lampião aceso'), ('escada', 'escada'),
            ('chave', 'chave pequena'), ('diario', 'diário'), ('mapa', 'mapa'),
            ('balde', 'balde'), ('balde_agua', "balde d'água"), ('fumo', 'fumo de rolo'),
            ('cachimbo', 'cachimbo'), ('garrafa', 'garrafa'), ('espinho', 'espinho'),
            ('chave_capela', 'chave grande'), ('vela', 'vela'), ('vela_acesa', 'vela acesa'),
            ('gorro', 'gorro do Saci')):
        g.item(key, name)

    rooms = {}
    for key, name in PLACES:
        rooms[key] = g.room(key, name, floor=art.FLOOR[key], minx=0, maxx=37)

    def obj(room, key, name, walk=None, face='auto', when=None, unless=None, box=None):
        r = rooms[room]
        b = box or LAY[room][key]
        return r.obj(key, name, b, walk=col(b) if walk is None else walk, face=face,
                     when=when, unless=unless)

    def exit_(room, key, name, to, x, walk=None, face='auto', cond=None, blocked=None):
        r = rooms[room]
        b = LAY[room][key]
        c = col(b) if walk is None else walk
        r.obj(key, name, b, walk=c, face=face)
        go = [sound('step'), goto(to, x)]
        if cond:
            r.on('IR', key, [if_(cond, go, [say(blocked)])])
        else:
            r.on('IR', key, go)

    # --- 1 PORTEIRA ----------------------------------------------------------------------------
    r = rooms['porteira']
    obj('porteira', 'placa', 'placa')
    obj('porteira', 'porteira', 'porteira')
    obj('porteira', 'cerca', 'cerca')
    obj('porteira', 'estrada', 'estrada', walk=1)
    exit_('porteira', 'terreiro', 'terreiro', 'terreiro', LEFT, walk=37,
          cond=flag('porteiraAberta'), blocked='A porteira está fechada.')
    r.on('OLHAR', 'placa', [say('FAZENDA BOA VISTA. Alguém pregou um papel embaixo: "VENDE-SE. '
                                'Tratar com o Dr. Grileiro."')])
    r.on('OLHAR', 'porteira', [say('Uma porteira velha de madeira. Dá para o terreiro da casa.')])
    for v in ('ABRIR', 'USAR'):
        r.on(v, 'porteira', [if_(flag('porteiraAberta'), [say('Já está aberta.')],
                                 [set_('porteiraAberta'), sound('door'), patch('open'),
                                  say('Nhéééc... Rangeu como um gato velho.')])])
    r.on('IR', 'porteira', [if_(flag('porteiraAberta'), [sound('step'), goto('terreiro', LEFT)],
                                [say('A porteira está fechada.')])])
    r.on('OLHAR', 'cerca', [say('A cerca da fazenda. Alguém trançou os arames, como se faz com '
                                'crina de cavalo.')])
    r.on('OLHAR', 'estrada', [say('A estrada de terra volta para a cidade.')])
    r.on('IR', 'estrada', [say('Nada disso! Uma noite aqui, e a fazenda é nossa.')])
    r.enter([if_(flag('porteiraAberta'), [patch2('open')]),
             if_(flag('sacilivre'), [patch2('end')])])
    r.tick([if_(and_(flag('sacilivre'), not_(flag('fim'))), [
        set_('fim'),
        sayc('grileiro', 'Bom dia, meninos! Passaram a noite? Pois assinem aqui a venda. Essa '
                         'fazenda é mal-assombrada, todo mundo sabe!'),
        tune('whistle'),
        sayc('saci', 'Mal-assombrada é a tua cara, doutor!'),
        sayc('narra', 'O Saci amarra os cadarços do doutor um no outro. Da mata, o Curupira '
                      'assobia. Lá no morro, o sino da capela toca sozinho.'),
        sound('bell'),
        sayc('grileiro', 'S-s-socorro! Fiquem com essa fazenda maluca!'),
        sayc('narra', 'O Dr. Grileiro pula no jipe e some na estrada, para nunca mais voltar.'),
        sayc('lucia', 'Olha, primo: o sol nasceu! A noite acabou... e a fazenda é nossa!'),
        sayc('saci', 'É de vocês. Mas o bambuzal é meu, hein?'),
        endgame()])])

    # --- 2 TERREIRO ----------------------------------------------------------------------------
    r = rooms['terreiro']
    obj('terreiro', 'casa_parede', 'casa')
    obj('terreiro', 'poco', 'poço')
    exit_('terreiro', 'casa', 'varanda', 'varanda', 3)
    exit_('terreiro', 'porteira', 'porteira', 'porteira', RIGHT - 2, walk=0)
    exit_('terreiro', 'curral', 'curral', 'curral', LEFT, walk=37)
    r.on('OLHAR', 'poco', [say('Um poço fundo. Lá embaixo, a lua se olha na água.')])
    r.on('OLHAR', 'casa_parede', [say('A casa do vovô Firmino: paredes brancas, janelas azuis. '
                                      'Todas as luzes estão apagadas.')])
    r.on('USAR', 'balde', 'poco', [take('balde'), give('balde_agua'), sound('splash'),
                                   say('Desci o balde e puxei: cheio de água geladinha.')])
    r.on('USAR', 'balde_agua', 'poco', [say('O balde já está cheio.')])
    r.on('USAR', 'poco', [say('Sem um balde, não tiro água nenhuma.')])
    r.tick([if_(and_(not_(flag('sacilivre')), rnd(31)), [tune('whistle')])])

    # --- 3 VARANDA -----------------------------------------------------------------------------
    r = rooms['varanda']
    obj('varanda', 'rede', 'rede')
    obj('varanda', 'janela', 'janela')
    obj('varanda', 'banco', 'banco')
    exit_('varanda', 'porta', 'porta', 'sala', 3)
    exit_('varanda', 'terreiro', 'terreiro', 'terreiro', 14, walk=0)
    r.on('OLHAR', 'porta', [say('A porta da frente, azul como as janelas. Está destrancada.')])
    r.on('ABRIR', 'porta', [sound('door'), goto('sala', 3)])
    r.on('OLHAR', 'rede', [say('Uma rede listrada. Ainda balança... mas não tem vento nenhum!')])
    r.on('USAR', 'rede', [say('Não é hora de dormir. A noite é curta!')])
    r.on('OLHAR', 'janela', [say('Pela janela vejo a sala escura. O relógio faz um barulho '
                                 'esquisito.')])
    r.on('OLHAR', 'banco', [say('O banco onde o vovô tomava café olhando o pasto.')])

    # --- 4 SALA --------------------------------------------------------------------------------
    r = rooms['sala']
    obj('sala', 'relogio', 'relógio')
    obj('sala', 'retrato', 'retrato')
    obj('sala', 'sofa', 'sofá')
    exit_('sala', 'varanda', 'varanda', 'varanda', 18)
    exit_('sala', 'corredor', 'corredor', 'corredor', LEFT + 1)
    exit_('sala', 'cozinha', 'cozinha', 'cozinha', LEFT + 1)
    r.on('OLHAR', 'relogio', [if_(flag('sacilivre'), [say('Tic-tac, tic-tac. Agora anda para a '
                                                          'frente, como deve ser.')],
                                  [say('O relógio anda para trás! Cat-tic, cat-tic...')])])
    r.on('USAR', 'relogio', [say('Mexi nos ponteiros, mas eles voltam a andar para trás.')])
    r.on('OLHAR', 'retrato', [if_(flag('chaveAchada'),
                                  [say('Só um prego na parede, onde estava a chave.')],
                                  [say('O vovô Firmino, de chapéu e barba branca. Parece que me '
                                       'olha... O quadro está meio torto.')])])
    for v in ('PEGAR', 'ABRIR', 'USAR'):
        r.on(v, 'retrato', [if_(flag('chaveAchada'), [say('Já olhei atrás do retrato.')],
                                [set_('chaveAchada'), patch('moved'), sound('pick'),
                                 give('chave'),
                                 say('Atrás do retrato, pendurada num prego: uma chave '
                                     'pequena!')])])
    r.on('OLHAR', 'sofa', [say('Um sofá verde, afundado no meio. Cheira a café com '
                               'biscoito.')])
    r.on('USAR', 'sofa', [say('Não é hora de sentar.')])
    r.enter([if_(flag('chaveAchada'), [patch2('moved')]),
             if_(flag('sacilivre'), [patch2('fixed')])])

    # --- 5 COZINHA -----------------------------------------------------------------------------
    r = rooms['cozinha']
    obj('cozinha', 'zefa', 'Dona Zefa')
    obj('cozinha', 'fogao', 'fogão a lenha')
    obj('cozinha', 'pao', 'pão de queijo', unless='pegouPao')
    obj('cozinha', 'fosforos', 'fósforos', unless='pegouFosforos')
    exit_('cozinha', 'sala', 'sala', 'sala', RIGHT - 1)
    exit_('cozinha', 'quintal', 'quintal', 'quintal', 3)
    r.on('OLHAR', 'zefa', [say('Dona Zefa, a cozinheira da fazenda. Faz o melhor pão de queijo '
                               'de Minas Gerais.')])
    zefa_hints = if_(not_(has('lampiao_aceso')), [
        sayc('zefa', 'Numa noite assim, luz é tudo. O lampião do seu Tião fica no paiol, ao '
                     'lado do curral.')], [
        if_(not_(flag('baúAberto')), [
            sayc('zefa', 'O seu avô escrevia tudo num diário. Guardava no baú do sótão. A '
                         'chave, ele escondia atrás do retrato dele mesmo, o vaidoso!')], [
            if_(not_(flag('ganhouGarrafa')), [
                sayc('zefa', 'Quem sabe onde está o Saci é o Curupira, lá na mata. E quem viu '
                             'o Curupira foi o Tião. Acorde aquele preguiçoso!')], [
                if_(not_(flag('mulaLivre')), [
                    sayc('zefa', 'A Mula-sem-cabeça não deixa ninguém subir o morro da '
                                 'capela. Coitada, é gente encantada...')], [
                    if_(not_(has('gorro')), [
                        sayc('zefa', 'Saci sem gorro não é Saci. Aposto que o doutor levou. '
                                     'Ele dorme no moinho, com aquele cachorro bravo.')], [
                        sayc('zefa', 'Vai, meu filho! Antes que o galo cante.')])])])])])
    r.on('FALAR', 'zefa', [if_(flag('falouZefa'), [zefa_hints], [
        set_('falouZefa'),
        sayc('zefa', 'Ah, os netos do seu Firmino! Que bom que vieram. Mas que noite '
                     'esquisita...'),
        sayc('zefa', 'Desde que aquele doutor da cidade apareceu, o Saci do bambuzal sumiu. '
                     'Sem ele, as lendas da fazenda ficaram soltas!'),
        sayc('zefa', 'Se querem ficar com a fazenda, achem o Saci. Peguem o que precisarem da '
                     'minha cozinha.')])])
    r.on('DAR', ANYITEM, 'zefa', [sayc('zefa', 'Não precisa, meu bem. Guarde pra você.')])
    r.on('OLHAR', 'fogao', [say('O fogão a lenha. Nunca se apaga, diz a Dona Zefa.')])
    r.on('USAR', 'vela', 'fogao', [take('vela'), give('vela_acesa'), sound('fire'),
                                   say('Acendi a vela no fogão.')])
    r.on('USAR', 'garrafa', 'fogao', [say('Quente demais! A garrafa ia rachar, com o Saci '
                                          'dentro.')])
    r.on('OLHAR', 'pao', [say('Uma cesta de pão de queijo, quentinho.')])
    r.on('PEGAR', 'pao', [set_('pegouPao'), patch('nopao'), give('pao'), sound('pick'),
                          sayc('zefa', 'Pode levar, meu filho! Saiu agora do forno.')])
    r.on('OLHAR', 'fosforos', [say('Uma caixa de fósforos na prateleira.')])
    r.on('PEGAR', 'fosforos', [set_('pegouFosforos'), patch('nofosf'), give('fosforos'),
                               sound('pick'), say('Peguei os fósforos.')])
    r.enter([if_(flag('pegouPao'), [patch2('nopao')]),
             if_(flag('pegouFosforos'), [patch2('nofosf')])])

    # --- 6 ESCRITÓRIO --------------------------------------------------------------------------
    r = rooms['escritorio']
    obj('escritorio', 'mapa', 'mapa', unless='pegouMapa')
    obj('escritorio', 'estante', 'estante')
    obj('escritorio', 'mesa', 'escrivaninha')
    obj('escritorio', 'janela', 'janela')
    exit_('escritorio', 'corredor', 'corredor', 'corredor', 6)
    mapa_txt = ('O mapa da fazenda, desenhado pelo vovô. Na mata, ele escreveu: "Pegada de '
                'Curupira engana. Ande sempre CONTRA as pegadas."')
    r.on('OLHAR', 'mapa', [say(mapa_txt)])
    r.on('PEGAR', 'mapa', [set_('pegouMapa'), patch('nomapa'), give('mapa'), sound('pick'),
                           say('Vou levar o mapa.')])
    r.on('OLHAR', 'estante', [say('Almanaques, livros de agronomia e um gordo "Lendas do '
                                  'Brasil", todo marcado.')])
    r.on('PEGAR', 'estante', [say('O vovô sublinhou: "O Curupira tem os pés virados para '
                                  'trás. Quem segue as pegadas dele, se perde."')])
    r.on('OLHAR', 'mesa', [say('A escrivaninha do vovô. Tinta, uma pena, e o mapa da '
                               'fazenda.')])
    r.on('ABRIR', 'mesa', [say('As gavetas só têm contas velhas e receitas da Dona Zefa.')])
    r.on('OLHAR', 'janela', [say('Lá fora, a mata. Uma luzinha pisca entre as árvores...')])
    r.enter([if_(flag('pegouMapa'), [patch2('nomapa')])])

    # --- 7 CORREDOR ----------------------------------------------------------------------------
    r = rooms['corredor']
    obj('corredor', 'alcapao', 'alçapão')
    obj('corredor', 'santos', 'quadro de santos')
    obj('corredor', 'quarto', 'quarto')
    obj('corredor', 'escada_posta', 'escada', when='escadaPosta')
    exit_('corredor', 'escritorio', 'escritório', 'escritorio', 18)
    exit_('corredor', 'sala', 'sala', 'sala', 17, walk=0)
    climb = [sound('step'), say('Subo devagarinho...'), goto('sotao', 4)]
    up = if_(holds_other('segurando'), climb, [
        if_(flag('segurando'), [say('Se eu soltar a escada, ela cai. Melhor trocar e mandar a '
                                    'outra pessoa subir.')],
            [say('Sozinha a escada não para em pé. Alguém precisa segurar.')])])
    r.on('OLHAR', 'alcapao', [say('Um alçapão no teto. Dá para o sótão. A cordinha está toda '
                                  'trançada, como crina de cavalo.')])
    for v in ('IR', 'ABRIR', 'USAR'):
        r.on(v, 'alcapao', [if_(flag('escadaPosta'), [up],
                                [say('Muito alto. Preciso de uma escada.')])])
    r.on('USAR', 'escada', 'alcapao', [
        take('escada'), set_('escadaPosta'), patch('ladder'), sound('step'), hold('segurando'),
        say('Encostei a escada no alçapão e estou segurando. Agora a outra pessoa pode '
            'subir.')])
    r.on('OLHAR', 'escada_posta', [say('A escada do paiol, encostada no alçapão.')])
    r.on('USAR', 'escada_posta', [if_(or_(flag('segurando'), holds_other('segurando')), [up],
                                [hold('segurando'),
                                 say('Pronto, estou segurando a escada. Agora a outra pessoa '
                                     'pode subir.')])])
    r.on('IR', 'escada_posta', [up])
    r.on('PEGAR', 'escada_posta', [say('Deixa a escada aí. Ainda vamos precisar dela.')])
    r.on('OLHAR', 'santos', [say('Um quadro de santos. São Benedito parece piscar para mim.')])
    r.on('OLHAR', 'quarto', [say('O quarto do vovô.')])
    for v in ('ABRIR', 'IR'):
        r.on(v, 'quarto', [say('Trancado. A Dona Zefa disse que ninguém entra lá desde o '
                               'enterro.')])
    r.enter([if_(flag('escadaPosta'), [patch2('ladder')])])

    # --- 8 SÓTÃO -------------------------------------------------------------------------------
    r = rooms['sotao']
    obj('sotao', 'bau', 'baú', when='sotaoClaro')
    obj('sotao', 'espelho', 'espelho', when='sotaoClaro')
    obj('sotao', 'janela', 'janela redonda', when='sotaoClaro')
    exit_('sotao', 'alcapao', 'alçapão', 'corredor', 15)
    open_chest = [set_('baúAberto'), patch('open'), sound('door'), give('diario'),
                  say('A chave serviu! Dentro do baú, embrulhado num pano: o diário do vovô.')]
    for v in ('ABRIR', 'USAR'):
        r.on(v, 'bau', [if_(flag('baúAberto'), [say('O baú está vazio agora.')], [
            if_(has('chave'), open_chest, [say('Trancado. Uma fechadura pequenininha.')])])])
    r.on('USAR', 'chave', 'bau', [if_(flag('baúAberto'), [say('Já está aberto.')], open_chest)])
    r.on('OLHAR', 'bau', [say('O baú do vovô, de madeira e ferro.')])
    r.on('OLHAR', 'espelho', [say('Por um instante, vi no espelho um menino de gorro vermelho '
                                  'atrás de mim! Olhei... ninguém.')])
    r.on('OLHAR', 'janela', [say('A janela redonda. Daqui se vê a fazenda inteira, e a mata '
                                 'escura lá no fundo.')])
    r.on('OLHAR', 'alcapao', [say('O alçapão, por onde subi.')])
    r.enter([if_(has('lampiao_aceso'), [set_('sotaoClaro'),
                                        if_(flag('baúAberto'), [patch2('open')])],
                 [clr('sotaoClaro'), clr('disseEscuro'), patch2('dark')])])
    r.tick([if_(and_(not_(flag('sotaoClaro')), not_(flag('disseEscuro'))), [
        set_('disseEscuro'), say('Escuro como breu! Sem luz não vejo nada aqui em cima.')])])

    # --- 9 QUINTAL -----------------------------------------------------------------------------
    r = rooms['quintal']
    obj('quintal', 'balde', 'balde', unless='pegouBalde')
    obj('quintal', 'roseira', 'roseira')
    obj('quintal', 'varal', 'varal')
    obj('quintal', 'galinheiro', 'galinheiro')
    exit_('quintal', 'cozinha', 'cozinha', 'cozinha', RIGHT - 1)
    exit_('quintal', 'rio', 'beira do rio', 'rio', RIGHT, walk=0)
    exit_('quintal', 'mata', 'mata', 'orla', LEFT + 1, walk=37)
    r.on('OLHAR', 'balde', [say('Um balde de lata, encostado na parede.')])
    r.on('PEGAR', 'balde', [set_('pegouBalde'), patch('nobalde'), give('balde'), sound('pick'),
                            say('Peguei o balde.')])
    r.on('OLHAR', 'roseira', [say('A roseira da vovó. Rosas vermelhas... e espinhos enormes.')])
    for v in ('PEGAR', 'USAR'):
        r.on(v, 'roseira', [if_(has('espinho'), [say('Já tenho um espinho. E um dedo furado.')],
                                [give('espinho'), sound('pick'),
                                 say('Ai! Furei o dedo. Mas consegui um espinho bem '
                                     'pontudo.')])])
    r.on('OLHAR', 'varal', [say('Lençóis no varal. Todos com nós nas pontas. Coisa de Saci?')])
    r.on('OLHAR', 'galinheiro', [say('As galinhas dormem... de cabeça para baixo, penduradas '
                                     'no poleiro.')])
    r.on('FALAR', 'galinheiro', [say('Có-có-ró? Nenhuma resposta.')])
    r.enter([if_(flag('pegouBalde'), [patch2('nobalde')])])
    r.tick([if_(and_(not_(flag('sacilivre')), rnd(31)), [tune('whistle')])])

    # --- 10 CURRAL -----------------------------------------------------------------------------
    r = rooms['curral']
    obj('curral', 'vacas', 'vacas')
    obj('curral', 'jaqueta', 'jaqueta')
    obj('curral', 'balde_curral', 'balde virado')
    exit_('curral', 'paiol', 'paiol', 'paiol', 4)
    exit_('curral', 'terreiro', 'terreiro', 'terreiro', RIGHT, walk=0)
    exit_('curral', 'pasto', 'pasto', 'pasto', LEFT, walk=37)
    r.on('OLHAR', 'vacas', [say('As vacas foram ordenhadas ao contrário: o leite voltou todo '
                                'para dentro!')])
    r.on('FALAR', 'vacas', [say('Muuu... Elas não estão de bom humor.')])
    r.on('OLHAR', 'balde_curral', [say('Um balde de leite, virado de boca para baixo. Vazio.')])
    r.on('PEGAR', 'balde_curral', [say('Está todo amassado e furado. Não serve.')])
    r.on('OLHAR', 'jaqueta', [if_(flag('pegouCachimbo'), [say('A jaqueta do seu Tião.')],
                                  [say('A jaqueta do seu Tião, pendurada no mourão. Tem '
                                       'alguma coisa no bolso.')])])
    for v in ('PEGAR', 'ABRIR', 'USAR'):
        r.on(v, 'jaqueta', [if_(flag('pegouCachimbo'), [say('O bolso está vazio.')],
                                [set_('pegouCachimbo'), give('cachimbo'), sound('pick'),
                                 say('No bolso da jaqueta: um cachimbo de barro, pequeno como '
                                     'um dedal!')])])

    # --- 11 PAIOL ------------------------------------------------------------------------------
    r = rooms['paiol']
    obj('paiol', 'tiao', 'Seu Tião', unless='tiaoAcordado')
    obj('paiol', 'tiao_acordado', 'Seu Tião', when='tiaoAcordado')
    obj('paiol', 'feno', 'feno')
    obj('paiol', 'escada', 'escada', unless='pegouEscada')
    obj('paiol', 'lampiao', 'lampião', unless='pegouLampiao')
    exit_('paiol', 'curral', 'curral', 'curral', 18)
    r.on('OLHAR', 'tiao', [say('Seu Tião, o caseiro. Dorme no feno e ronca como um trator.')])
    r.on('FALAR', 'tiao', [say('Seu Tião? SEU TIÃO!'), sayc('tiao', 'Zzzz... hã... zzzz...'),
                           say('Nada acorda esse homem.')])
    r.on('USAR', 'balde', 'tiao', [say('O balde está vazio.')])
    r.on('USAR', 'balde_agua', 'tiao', [
        take('balde_agua'), give('balde'), sound('splash'), set_('tiaoAcordado'),
        patch('awake'),
        sayc('tiao', 'AAAAI! Que é isso?! ... Ah, são os netos do seu Firmino.'),
        sayc('tiao', 'Escutem: ontem vi aquele doutor da cidade entrar na mata com uma garrafa. '
                     'E vi o Curupira tomar a garrafa dele!'),
        sayc('tiao', 'O doutor saiu correndo, deixou cair o cachimbo do Saci no pasto. Eu achei '
                     'e guardei no bolso da minha jaqueta, lá no curral.'),
        sayc('tiao', 'Se forem à mata, levem fumo: o Curupira não resiste. Tomem o meu.'),
        give('fumo')])
    r.on('OLHAR', 'tiao_acordado', [say('Seu Tião, molhado e mal-humorado.')])
    r.on('FALAR', 'tiao_acordado', [
        sayc('tiao', 'Na mata, cuidado com as pegadas do Curupira. Ele tem os pés virados para '
                     'trás!')])
    r.on('DAR', 'fumo', 'tiao_acordado', [sayc('tiao', 'Não, não, é pro Curupira!')])
    r.on('OLHAR', 'feno', [say('Feno cheiroso. Perfeito para um cochilo, se a noite fosse '
                               'normal.')])
    r.on('OLHAR', 'escada', [say('Uma escada de madeira, encostada na parede.')])
    r.on('PEGAR', 'escada', [set_('pegouEscada'), patch('noescada'), give('escada'),
                             sound('pick'), say('Peguei a escada. Pesadinha!')])
    r.on('OLHAR', 'lampiao', [say('Um lampião de querosene, pendurado num gancho.')])
    r.on('PEGAR', 'lampiao', [set_('pegouLampiao'), patch('nolamp'), give('lampiao'),
                              sound('pick'), say('Peguei o lampião. Está apagado.')])
    r.enter([if_(flag('pegouEscada'), [patch2('noescada')]),
             if_(flag('pegouLampiao'), [patch2('nolamp')]),
             if_(flag('tiaoAcordado'), [patch2('awake')])])

    # --- 12 PASTO ------------------------------------------------------------------------------
    r = rooms['pasto']
    obj('pasto', 'mula', 'Mula-sem-cabeça', unless='mulaLivre')
    obj('pasto', 'rosa', 'Dona Rosa', when='mulaLivre')
    exit_('pasto', 'curral', 'curral', 'curral', RIGHT, walk=0)
    exit_('pasto', 'morro', 'morro', 'estrada', LEFT, walk=37, cond=flag('mulaLivre'),
          blocked='A mula galopa na frente da estrada. Não deixa ninguém passar!')
    r.on('OLHAR', 'mula', [say('A Mula-sem-cabeça! Galopa sem parar, soltando fogo pelo '
                               'pescoço.')])
    r.on('FALAR', 'mula', [say('Ela não tem cabeça. Nem orelhas para me ouvir.')])
    r.on('USAR', 'lampiao_aceso', 'mula', [
        hold('mulaParada'), patch('parada'), sound('neigh'),
        say('Ergo o lampião... A luz hipnotiza a mula! Ela parou! Rápido, alguém faça alguma '
            'coisa!')])
    r.on('USAR', 'lampiao', 'mula', [say('Apagado, o lampião não serve de nada.')])
    r.on('USAR', 'espinho', 'mula', [if_(holds_other('mulaParada'), [
        sound('neigh'), set_('mulaLivre'), clr('mulaParada'), patch('rosa'),
        tune('solved'), take('espinho'),
        sayc('narra', 'Uma gota de sangue... e o encanto se quebra! No lugar da mula aparece '
                      'uma senhora de lenço azul.'),
        sayc('rosa', 'Graças a Deus! Eu sou a Rosa, a zeladora da capela. Aquele doutor me '
                     'deixou assim, com uma maldição comprada na cidade!'),
        sayc('rosa', 'Tomem a chave da capela. Lá tem vela benta: o diário do seu Firmino diz '
                     'para que serve.'),
        give('chave_capela')], [
        if_(flag('mulaParada'), [say('Minhas mãos estão ocupadas com o lampião! Outra pessoa '
                                     'precisa fazer isso.')],
            [say('Ela não para quieta! Primeiro alguém precisa distrair a mula.')])])])
    r.on('FALAR', 'rosa', [sayc('rosa', 'Vela benta derrete qualquer lacre de feitiço. E o '
                                        'Saci adora cachimbo, gorro e assobio.')])
    r.on('OLHAR', 'rosa', [say('Dona Rosa, a zeladora da capela. Ainda cheira a fumaça.')])
    r.enter([if_(flag('mulaLivre'), [patch2('rosa')])])
    r.tick([if_(and_(not_(flag('mulaLivre')), not_(flag('mulaParada'))), [
        if_(flag('mulaPasso'), [clr('mulaPasso'), patch('un_m1')],
            [set_('mulaPasso'), patch('m1'), if_(rnd(7), [sound('neigh')])])])])

    # --- 13 ESTRADA DO MORRO ------------------------------------------------------------------
    r = rooms['estrada']
    obj('estrada', 'capela', 'capela')
    obj('estrada', 'porta_capela', 'porta', walk=30)
    exit_('estrada', 'pasto', 'pasto', 'pasto', RIGHT, walk=0)
    open_chapel = [set_('capelaAberta'), patch('open'), sound('door'),
                   say('A chave grande gira com um estalo. A capela está aberta!')]
    r.on('OLHAR', 'capela', [say('A capelinha de São Benedito, lá no alto do morro.')])
    for v in ('ABRIR', 'IR'):
        r.on(v, 'porta_capela', [if_(flag('capelaAberta'), [sound('step'), goto('capela', 4)], [
            if_(has('chave_capela'), open_chapel, [say('Trancada.')])])])
    r.on('USAR', 'chave_capela', 'porta_capela', [if_(flag('capelaAberta'),
                                                      [say('Já está aberta.')], open_chapel)])
    r.enter([if_(flag('capelaAberta'), [patch2('open')])])

    # --- 14 CAPELA -----------------------------------------------------------------------------
    r = rooms['capela']
    obj('capela', 'velas', 'velas', unless='pegouVela')
    obj('capela', 'altar', 'altar')
    obj('capela', 'sino', 'corda do sino')
    obj('capela', 'vitral', 'vitral')
    exit_('capela', 'estrada', 'porta', 'estrada', 30)
    r.on('OLHAR', 'velas', [say('Velas bentas, nos castiçais do altar.')])
    r.on('PEGAR', 'velas', [set_('pegouVela'), patch('novelas'), give('vela'), sound('pick'),
                            say('Uma vela benta. A Dona Rosa não vai se importar.')])
    r.on('OLHAR', 'altar', [say('O altar, com toalha de renda.')])
    for v in ('USAR', 'PEGAR'):
        r.on(v, 'sino', [sound('bell'), say('BLÉM! BLÉM! O som ecoa pela fazenda inteira.')])
    r.on('OLHAR', 'sino', [say('A corda do sino.')])
    r.on('OLHAR', 'vitral', [say('Um vitral redondo, vermelho e azul.')])
    r.enter([if_(flag('pegouVela'), [patch2('novelas')])])

    # --- 15 BEIRA DO RIO -----------------------------------------------------------------------
    r = rooms['rio']
    obj('rio', 'rio', 'rio')
    exit_('rio', 'moinho', 'moinho', 'moinho', RIGHT, walk=0)
    exit_('rio', 'quintal', 'quintal', 'quintal', LEFT + 1, walk=37)
    r.on('OLHAR', 'rio', [say('O rio corre manso. Dizem que a Iara mora aqui. Melhor não '
                              'cantar.')])
    r.on('USAR', 'balde', 'rio', [say('A margem é funda e escorregadia. Melhor tirar água do '
                                      'poço.')])
    r.tick([if_(and_(not_(flag('sacilivre')), rnd(63)), [tune('whistle')])])

    # --- 16 MOINHO -----------------------------------------------------------------------------
    r = rooms['moinho']
    obj('moinho', 'moinho', 'moinho')
    obj('moinho', 'janela_moinho', 'janela')
    obj('moinho', 'roda', "roda d'água")
    obj('moinho', 'jipe', 'jipe', walk=26)
    obj('moinho', 'cachorro', 'cachorro', walk=21)
    exit_('moinho', 'rio', 'rio', 'rio', LEFT, walk=37)
    r.on('OLHAR', 'moinho', [say('O moinho velho. Lá dentro alguém ronca alto.')])
    r.on('ABRIR', 'moinho', [say('Trancado por dentro. Ainda bem: o Dr. Grileiro está aí, '
                                 'dormindo.')])
    r.on('OLHAR', 'janela_moinho', [say('Pela janela, vejo o Dr. Grileiro roncando numa rede, '
                                        'abraçado numa pasta de papéis.')])
    r.on('OLHAR', 'roda', [say("A roda d'água gira... ao contrário, claro.")])
    r.on('OLHAR', 'jipe', [say('O jipe verde do Dr. Grileiro. O porta-luvas está fechado.')])
    r.on('OLHAR', 'cachorro', [if_(flag('cachorroDorme'),
                                   [say('O cachorro dorme de barriga cheia.')],
                                   [say('Um cachorro bravo, amarrado no jipe. Rosna para mim.')])])
    r.on('FALAR', 'cachorro', [if_(flag('cachorroDorme'), [say('Shhh... deixa ele dormir.')],
                                   [say('Bom menino... Grrrr! Não é um bom menino.')])])
    r.on('DAR', 'pao', 'cachorro', [take('pao'), set_('cachorroDorme'), patch('dorme'),
                                    sound('pick'),
                                    say('Nhac! Comeu o pão de queijo inteiro... e caiu no '
                                        'sono, roncando como o dono.')])
    r.on('DAR', ANYITEM, 'cachorro', [say('Ele cheirou e rosnou. Quer coisa de comer.')])
    for v in ('ABRIR', 'USAR'):
        r.on(v, 'jipe', [if_(flag('cachorroDorme'), [
            if_(flag('pegouGorro'), [say('O porta-luvas está vazio.')], [
                set_('pegouGorro'), patch('aberto'), give('gorro'), sound('pick'),
                tune('solved'),
                say('No porta-luvas: um gorro vermelho! O gorro do Saci!')])],
            [say('O cachorro avança! Não consigo chegar perto do jipe.')])])
    r.enter([if_(flag('cachorroDorme'), [patch2('dorme')]),
             if_(flag('pegouGorro'), [patch2('aberto')])])

    # --- 17-19 A MATA: the footprints point the wrong way ---------------------------------------
    lost = [sound('step'), say('Segui as pegadas... andei, andei... e voltei para a orla da '
                               'mata!'), goto('orla', 18)]
    for key, prints, right_way, nxt, nx in (('orla', 'esquerda', 'trilha_dir', 'trilha', LEFT),
                                            ('trilha', 'direita', 'trilha_esq', 'grota', RIGHT),
                                            ('grota', 'esquerda', 'trilha_dir', 'mata', LEFT)):
        r = rooms[key]
        obj(key, 'pegadas', 'pegadas')
        for side in ('trilha_esq', 'trilha_dir'):
            b = LAY[key][side]
            r.obj(side, 'trilha', b, walk=0 if side == 'trilha_esq' else 37)
            r.on('IR', side, [sound('step'), goto(nxt, nx)] if side == right_way else lost)
        r.on('OLHAR', 'pegadas', [say('Pegadas de pés pequenos, com os dedos apontando para a '
                                      '%s.' % prints)])
    obj('orla', 'quintal', 'quintal')
    rooms['orla'].on('IR', 'quintal', [sound('step'), goto('quintal', RIGHT - 1)])
    obj('grota', 'riacho', 'riacho')
    rooms['grota'].on('OLHAR', 'riacho', [say('Um riacho. A água corre morro acima.')])
    rooms['orla'].tick([if_(and_(not_(flag('sacilivre')), rnd(31)), [tune('whistle')])])

    # --- 20 MATA FUNDA -------------------------------------------------------------------------
    r = rooms['mata']
    obj('mata', 'curupira', 'Curupira')
    obj('mata', 'garrafa', 'garrafa', unless='ganhouGarrafa')
    obj('mata', 'figueira', 'figueira')
    exit_('mata', 'orla', 'orla da mata', 'orla', 18, walk=37)
    r.on('OLHAR', 'curupira', [say('O Curupira! Um menino de cabelo de fogo, com os pés virados '
                                   'para trás.')])
    r.on('FALAR', 'curupira', [if_(flag('ganhouGarrafa'), [
        sayc('curupira', 'Vá, vá. E diga ao Saci que ele me deve uma!')], [
        sayc('curupira', 'Quem entra na minha mata sem pedir licença?'),
        sayc('curupira', 'Aquele homem da cidade veio cortar minhas árvores. Tomei dele essa '
                         'garrafa, com o Saci dentro.'),
        sayc('curupira', 'Querem o Saci? Aqui nada é de graça. O que vocês têm para mim?')])])
    r.on('DAR', 'fumo', 'curupira', [
        take('fumo'), set_('ganhouGarrafa'), patch('nogarrafa'), tune('solved'),
        sayc('curupira', 'Fumo de rolo! Hmmm, cheiroso. Negócio fechado.'),
        sayc('curupira', 'Levem a garrafa. Mas cuidado: está lacrada com cera de feitiço.'),
        give('garrafa')])
    r.on('DAR', 'pao', 'curupira', [sayc('curupira', 'Pão de queijo? Prefiro outra coisa... '
                                                     'algo que se fuma.')])
    r.on('DAR', ANYITEM, 'curupira', [sayc('curupira', 'Isso? Não me interessa.')])
    r.on('PEGAR', 'garrafa', [sayc('curupira', 'Nem pense nisso! Tudo tem seu preço.')])
    r.on('OLHAR', 'garrafa', [say('Uma garrafa de vidro. Dentro, um menino de uma perna só, '
                                  'muito bravo: o Saci!')])
    r.on('FALAR', 'garrafa', [sayc('saci', 'Me tira daqui! Esse Curupira pão-duro não me '
                                           'solta!')])
    r.on('OLHAR', 'figueira', [say('Uma figueira enorme, de raízes que parecem cobras.')])
    r.enter([if_(flag('ganhouGarrafa'), [patch2('nogarrafa')])])

    # --- the things (anywhere) -----------------------------------------------------------------
    g.on('OLHAR', 'fosforos', [say('Uma caixa de fósforos da cozinha.')])
    g.on('OLHAR', 'pao', [say('Pão de queijo quentinho. Que cheiro!')])
    g.on('USAR', 'pao', [say('Dá vontade de comer, mas alguém pode precisar mais.')])
    g.on('OLHAR', 'lampiao', [say('Um lampião de querosene, apagado.')])
    g.on('OLHAR', 'lampiao_aceso', [say('O lampião aceso. Ilumina tudo em volta.')])
    g.on('OLHAR', 'escada', [say('Uma escada de madeira. Alcança o teto de qualquer casa.')])
    g.on('OLHAR', 'chave', [say('Uma chave pequena e enferrujada. De baú, talvez.')])
    g.on('OLHAR', 'mapa', [say(mapa_txt)])
    g.on('OLHAR', 'balde', [say('Um balde de lata, vazio.')])
    g.on('OLHAR', 'balde_agua', [say('Um balde cheio de água gelada.')])
    g.on('OLHAR', 'fumo', [say('O fumo de rolo do seu Tião. Que cheiro forte!')])
    g.on('OLHAR', 'cachimbo', [say('Um cachimbo de barro pequenininho. Só pode ser do Saci.')])
    g.on('OLHAR', 'espinho', [say('Um espinho de roseira, bem pontudo.')])
    g.on('OLHAR', 'chave_capela', [say('A chave grande da capela.')])
    g.on('OLHAR', 'vela', [say('Uma vela benta, da capela.')])
    g.on('OLHAR', 'vela_acesa', [say('A vela benta, acesa. A chama nem balança.')])
    g.on('OLHAR', 'gorro', [say('O gorro vermelho do Saci. Dizem que quem o veste ganha um '
                                'desejo... mas não é meu.')])
    g.on('USAR', 'gorro', [say('Não! O gorro é do Saci.')])
    g.on('OLHAR', 'garrafa', [say('O Saci, preso na garrafa, de braços cruzados. A rolha está '
                                  'lacrada com cera.')])
    g.on('OLHAR', 'diario', [
        say('O diário do vovô. Algumas páginas marcadas...'),
        sayc('narra', '"A Mula-sem-cabeça é gente encantada. Uma gota de sangue, tirada com um '
                      'espinho, quebra o encanto."'),
        sayc('narra', '"Saci preso em garrafa: o lacre de cera só derrete com a chama de vela '
                      'benta. E sem o gorro, o Saci não tem poder."'),
        sayc('narra', '"O Curupira gosta de fumo. Na mata dele, quem segue as pegadas se '
                      'perde."')])
    for v in ('USAR', 'ABRIR'):
        g.on(v, 'diario', [say('Melhor OLHAR o diário: é para ler.')])
    g.on('FALAR', 'garrafa', [if_(and_(has('gorro'), has('cachimbo')), [
        sayc('saci', 'Meu gorro! Meu cachimbo! Agora sim: derrete essa cera e me solta!')], [
        sayc('saci', 'Me tira daqui! Mas sem o meu gorro e o meu cachimbo eu não saio, que eu '
                     'não sou bobo.'),
        sayc('saci', 'O doutor levou meu gorro pro moinho. E o cachimbo caiu quando eu fugi, '
                     'lá pelo pasto.')])])
    for v in ('ABRIR', 'USAR'):
        g.on(v, 'garrafa', [say('A rolha está lacrada com cera. Preciso derreter a cera.')])
    free_saci = [if_(and_(has('gorro'), has('cachimbo')), [
        take('garrafa'), take('gorro'), take('cachimbo'), set_('sacilivre'), sound('fire'),
        tune('whistle'),
        sayc('narra', 'A chama da vela benta derrete a cera. A rolha salta... PLOFT!'),
        sayc('saci', 'LIVRE! Meu gorro! Meu cachimbo! Agora sim, eu sou o Saci!'),
        sayc('saci', 'O dia vai nascer, e aquele doutor vai aparecer na porteira com os '
                     'papéis. Vão para lá, que eu cuido do resto!')], [
        sayc('saci', 'Calma! Sem o meu gorro e o meu cachimbo eu não saio daqui!')])]
    g.on('USAR', 'vela_acesa', 'garrafa', free_saci)
    g.on('USAR', 'garrafa', 'vela_acesa', free_saci)
    g.on('USAR', 'vela', 'garrafa', [say('A vela está apagada.')])
    g.on('USAR', 'fosforos', 'garrafa', [say('O fósforo apaga antes de amolecer a cera. Preciso '
                                             'de uma chama que dure.')])
    g.on('USAR', 'lampiao_aceso', 'garrafa', [say('A cera nem amolece. Lacre de feitiço pede '
                                                  'chama de vela benta.')])
    light_lamp = [take('lampiao'), give('lampiao_aceso'), sound('fire'),
                  say('Risquei um fósforo: o lampião acendeu!')]
    g.on('USAR', 'fosforos', 'lampiao', light_lamp)
    g.on('USAR', 'lampiao', 'fosforos', light_lamp)
    light_candle = [take('vela'), give('vela_acesa'), sound('fire'), say('Acendi a vela.')]
    g.on('USAR', 'fosforos', 'vela', light_candle)
    g.on('USAR', 'vela', 'fosforos', light_candle)
    g.on('USAR', 'lampiao_aceso', 'vela', light_candle)
    g.on('USAR', 'vela', 'lampiao_aceso', light_candle)
    g.on('USAR', 'lampiao', [say('Está apagado. Preciso de fogo.')])
    g.on('USAR', 'balde_agua', ANY, [say('Melhor não molhar isso.')])

    # --- the heroes ------------------------------------------------------------------------------
    banter = if_(not_(flag('falouZefa')),
                 [sayc('lucia', 'Primo, vamos falar com a Dona Zefa, na cozinha? Ela sabe tudo '
                                'desta fazenda.')], [
                     if_(not_(has('lampiao_aceso')),
                         [sayc('lucia', 'Precisamos de luz. Onde será que tem um lampião?')],
                         [sayc('lucia', 'Lembra: uma pessoa segura, a outra faz. Somos uma '
                                        'dupla!')])])
    g.on('FALAR', 'lucia', [banter])
    g.on('FALAR', 'voce', [say('Prima, está com medo?'),
                           sayc('lucia', 'Eu? Medo nenhum! ... Um pouquinho.')])
    g.on('OLHAR', 'lucia', [say('A prima Lúcia. Corajosa, mas dorme de luz acesa.')])
    g.on('OLHAR', 'voce', [sayc('lucia', 'Meu primo da capital. Nunca viu uma vaca de perto.')])
    g.on('DAR', ANYITEM, 'lucia', [xfer(), sayc('lucia', 'Pode deixar comigo!')])
    g.on('DAR', ANYITEM, 'voce', [xfer(), say('Pronto, primo, é seu.')])

    # --- the defaults ----------------------------------------------------------------------------
    g.on('OLHAR', ANY, [say('Nada de especial.')])
    g.on('PEGAR', ANYITEM, [say('Já está comigo.')])
    g.on('PEGAR', ANY, [say('Não dá para levar isso.')])
    g.on('USAR', ANYITEM, ANY, [say('Assim não funciona.')])
    g.on('USAR', ANY, [say('Não sei como usar isso.')])
    g.on('ABRIR', ANY, [say('Não abre.')])
    g.on('FALAR', ANY, [say('Não responde. Ainda bem.')])
    g.on('DAR', ANY, ANY, [say('Acho que não quer.')])

    # --- the start ---------------------------------------------------------------------------------
    g.start_room = 'porteira'
    g.start_x = [14, 22]
    g.start_ops = [
        sayc('narra', 'Minas Gerais, 1984. O advogado deixou os dois primos na porteira da '
                      'Fazenda Boa Vista e foi embora depressa.'),
        sayc('narra', 'A condição do testamento do vovô Firmino: passar UMA noite na fazenda. '
                      'Ao nascer do sol, ela será de vocês.'),
        sayc('lucia', 'Que lugar esquisito, primo... Ouviu esse assobio?'),
        tune('whistle'),
        say('Deve ser o vento. Vamos entrar.')]
    return g
