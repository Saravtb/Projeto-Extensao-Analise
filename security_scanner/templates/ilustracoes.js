/* Biblioteca de ilustracoes SVG do painel: personagens, objetos e cenas por regra.
   Cada cena mostra "como esta hoje" (vermelho) e "como deveria ficar" (verde). */
const C = {bad:'#b3261e', badBg:'#fbe9e7', ok:'#1f7a4c', okBg:'#e6f3ec', ink:'#14171c', mut:'#566070', line:'#c9cfd6',
  blue:'#1f5fbf', blueBg:'#e3ecfa', amber:'#8a6500', amberBg:'#fff4c7', dark:'#14171c', pin:'#d4500a'};

const T = (x, y, t, o = {}) => {
  const ls = String(t).split('\n'), s = o.s || 13;
  return `<text x="${x}" y="${y}" text-anchor="${o.a || 'middle'}" font-size="${s}" font-weight="${o.w || 600}" fill="${o.c || C.ink}">` +
    ls.map((l, i) => `<tspan x="${x}" dy="${i ? s + 2 : 0}">${esc(l)}</tspan>`).join('') + '</text>';
};
const lab = (x, y, l, c) => l ? T(x, y, l, {s: 12, c}) : '';

/* personagens: formas planas e neutras; quem nao deveria entrar aparece vazado, em contorno tracejado */
const pessoa = (x, y, l, cor = C.blue) =>
  `<circle cx="${x}" cy="${y - 8}" r="11" fill="${cor}"/>` +
  `<path d="M${x - 17} ${y + 26}v-8a17 14 0 0 1 34 0v8z" fill="${cor}"/>` + lab(x, y + 43, l);
const invasor = (x, y, l = 'Invasor') =>
  `<circle cx="${x}" cy="${y - 8}" r="11" fill="#fff" stroke="${C.bad}" stroke-width="2.2" stroke-dasharray="4 3"/>` +
  `<path d="M${x - 17} ${y + 26}v-8a17 14 0 0 1 34 0v8z" fill="#fff" stroke="${C.bad}" stroke-width="2.2" stroke-dasharray="4 3"/>` +
  `<text x="${x}" y="${y - 3}" text-anchor="middle" font-size="14" font-weight="800" fill="${C.bad}">?</text>` + lab(x, y + 43, l, C.bad);
const robo = (x, y, l) =>
  `<rect x="${x - 14}" y="${y - 12}" width="28" height="22" rx="5" fill="#fff" stroke="${C.bad}" stroke-width="2"/>` +
  `<path d="M${x} ${y - 12}v-6" stroke="${C.bad}" stroke-width="2"/><circle cx="${x}" cy="${y - 20}" r="2.5" fill="${C.bad}"/>` +
  `<circle cx="${x - 6}" cy="${y - 2}" r="2.5" fill="${C.bad}"/><circle cx="${x + 6}" cy="${y - 2}" r="2.5" fill="${C.bad}"/>` + lab(x, y + 28, l, C.bad);

/* objetos */
const servidor = (x, y, l, o = {}) =>
  `<rect x="${x - 30}" y="${y - 24}" width="60" height="48" rx="6" fill="#fff" stroke="${o.c || C.ink}" stroke-width="2"/>` +
  `<path d="M${x - 30} ${y - 8}h60M${x - 30} ${y + 8}h60" stroke="${C.line}" stroke-width="1.5"/>` +
  [-16, 0, 16].map(d => `<circle cx="${x - 20}" cy="${y + d}" r="2.5" fill="${o.led || C.ok}"/>`).join('') + lab(x, y + 42, l);
const cadeado = (x, y, aberto, cor) =>
  `<rect x="${x - 7}" y="${y - 1}" width="14" height="11" rx="2" fill="${cor}"/>` +
  `<path d="M${x - 4} ${y - 1}v-4a4 4 0 0 1 8 0${aberto ? '' : 'v4'}" fill="none" stroke="${cor}" stroke-width="2"/>`;
const porta = (x, y, aberta, l) => aberta
  ? `<rect x="${x - 18}" y="${y - 28}" width="36" height="56" rx="3" fill="${C.dark}"/>` +
    `<path d="M${x - 18} ${y - 28}l-16 6v56l16-6z" fill="${C.amber}" stroke="${C.ink}" stroke-width="1.5"/>` +
    cadeado(x + 28, y - 28, true, C.bad) + lab(x, y + 44, l, C.bad)
  : `<rect x="${x - 18}" y="${y - 28}" width="36" height="56" rx="3" fill="${C.amberBg}" stroke="${C.ink}" stroke-width="2"/>` +
    `<circle cx="${x + 9}" cy="${y + 8}" r="2.5" fill="${C.ink}"/>` + cadeado(x, y - 12, false, C.ok) + lab(x, y + 44, l, C.ok);
const papel = (x, y, l, c = C.ink) =>
  `<rect x="${x - 22}" y="${y - 28}" width="44" height="56" rx="4" fill="#fff" stroke="${c}" stroke-width="2"/>` +
  `<path d="M${x - 14} ${y - 16}h28M${x - 14} ${y - 6}h28M${x - 14} ${y + 4}h28M${x - 14} ${y + 14}h16" stroke="${C.line}" stroke-width="2.5" stroke-linecap="round"/>` + lab(x, y + 44, l);
const envelope = (x, y, l) =>
  `<rect x="${x - 24}" y="${y - 16}" width="48" height="32" rx="4" fill="#fff" stroke="${C.ink}" stroke-width="2"/>` +
  `<path d="M${x - 24} ${y - 14}L${x} ${y + 4}L${x + 24} ${y - 14}" fill="none" stroke="${C.ink}" stroke-width="2"/>` + lab(x, y + 32, l);
const planilha = (x, y, l) =>
  `<rect x="${x - 28}" y="${y - 22}" width="56" height="44" rx="4" fill="#fff" stroke="${C.ok}" stroke-width="2"/>` +
  `<rect x="${x - 28}" y="${y - 22}" width="56" height="11" rx="3" fill="${C.ok}"/>` +
  `<path d="M${x - 28} ${y}h56M${x - 28} ${y + 11}h56M${x - 9} ${y - 11}v33M${x + 10} ${y - 11}v33" stroke="${C.line}" stroke-width="1.5"/>` + lab(x, y + 38, l);
const nuvem = (x, y, l, o = {}) =>
  `<path d="M${x - 26} ${y + 14}a12 12 0 0 1 2-24a16 16 0 0 1 30-4a13 13 0 0 1 12 28z" fill="${o.f || C.blueBg}" stroke="${o.c || C.blue}" stroke-width="2"/>` + lab(x, y + 34, l);
const engrenagem = (x, y, l, c = C.blue) =>
  `<g transform="translate(${x} ${y})">${[0, 45, 90, 135].map(a => `<rect x="-4" y="-22" width="8" height="44" rx="2" fill="${c}" transform="rotate(${a})"/>`).join('')}` +
  `<circle r="15" fill="${C.blueBg}" stroke="${c}" stroke-width="3"/><circle r="5" fill="${c}"/></g>` + lab(x, y + 38, l);
const pino = (x, y) =>
  `<path d="M${x} ${y + 16}C${x - 16} ${y - 2} ${x - 12} ${y - 18} ${x} ${y - 18}C${x + 12} ${y - 18} ${x + 16} ${y - 2} ${x} ${y + 16}z" fill="${C.pin}" stroke="${C.ink}" stroke-width="1.5"/><circle cx="${x}" cy="${y - 6}" r="4.5" fill="#fff"/>`;
const chave = (x, y, cor = C.amber) =>
  `<circle cx="${x - 10}" cy="${y}" r="7" fill="none" stroke="${cor}" stroke-width="3"/><path d="M${x - 3} ${y}h18M${x + 9} ${y}v6M${x + 15} ${y}v5" stroke="${cor}" stroke-width="3" stroke-linecap="round"/>`;
const relogio = (x, y, l, cor = C.mut) =>
  `<circle cx="${x}" cy="${y}" r="18" fill="#fff" stroke="${cor}" stroke-width="3"/><path d="M${x} ${y - 10}V${y}l8 5" fill="none" stroke="${cor}" stroke-width="3" stroke-linecap="round"/>` + lab(x, y + 34, l, cor);
const escudo = (x, y, l, cor = C.ok) =>
  `<path d="M${x} ${y - 20}l17 6v10c0 12-8 20-17 24-9-4-17-12-17-24v-10z" fill="${C.okBg}" stroke="${cor}" stroke-width="2.5"/>` +
  `<path d="M${x - 7} ${y + 1}l5 5 10-11" fill="none" stroke="${cor}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>` + lab(x, y + 36, l, cor);
const celular = (x, y, l) =>
  `<rect x="${x - 16}" y="${y - 28}" width="32" height="56" rx="6" fill="#fff" stroke="${C.ink}" stroke-width="2"/>` +
  `<rect x="${x - 12}" y="${y - 20}" width="24" height="38" rx="2" fill="${C.okBg}"/><path d="M${x - 7} ${y - 10}h14v8h-9l-3 3z" fill="${C.ok}"/>` + lab(x, y + 44, l);
const cofre = (x, y, l) =>
  `<rect x="${x - 27}" y="${y - 24}" width="54" height="48" rx="6" fill="${C.okBg}" stroke="${C.ok}" stroke-width="2.5"/>` +
  `<circle cx="${x - 4}" cy="${y}" r="10" fill="#fff" stroke="${C.ok}" stroke-width="2"/><path d="M${x - 4} ${y - 6}v6l4 3" stroke="${C.ok}" stroke-width="2" fill="none"/><path d="M${x + 17} ${y - 6}v12" stroke="${C.ok}" stroke-width="3" stroke-linecap="round"/>` + lab(x, y + 42, l);
const cal = (x, y, l) =>
  `<rect x="${x - 20}" y="${y - 20}" width="40" height="38" rx="4" fill="#fff" stroke="${C.ink}" stroke-width="2"/><rect x="${x - 20}" y="${y - 20}" width="40" height="11" rx="3" fill="${C.bad}"/>` + T(x, y + 10, l, {s: 11, w: 700});
const olho = (x, y, cor = C.bad) =>
  `<path d="M${x - 15} ${y}Q${x} ${y - 13} ${x + 15} ${y}Q${x} ${y + 13} ${x - 15} ${y}z" fill="#fff" stroke="${cor}" stroke-width="2"/><circle cx="${x}" cy="${y}" r="4" fill="${cor}"/>`;
const caixa = (x, y, l, c = C.ink, f = '#fff') => {
  const n = String(l).split('\n').length;
  return `<rect x="${x - 38}" y="${y - 24}" width="76" height="48" rx="8" fill="${f}" stroke="${c}" stroke-width="2"/>` + T(x, y + 4 - (n - 1) * 7, l, {s: 12});
};
const parede = (x, y, l) =>
  `<rect x="${x - 22}" y="${y - 33}" width="44" height="66" rx="3" fill="#e5d5c3" stroke="${C.ink}" stroke-width="2"/>` +
  `<path d="M${x - 22} ${y - 11}h44M${x - 22} ${y + 11}h44M${x} ${y - 33}v22M${x - 11} ${y - 11}v22M${x + 11} ${y - 11}v22M${x} ${y + 11}v22" stroke="${C.ink}" stroke-width="1.2"/>` + lab(x, y + 49, l, C.bad);

/* sinais */
const alerta = (x, y, cor = C.bad) =>
  `<path d="M${x} ${y - 14}L${x + 15} ${y + 11}H${x - 15}z" fill="${cor}" stroke="#fff" stroke-width="2" stroke-linejoin="round"/><text x="${x}" y="${y + 8}" text-anchor="middle" font-size="15" font-weight="800" fill="#fff">!</text>`;
const checkc = (x, y, r = 12) =>
  `<circle cx="${x}" cy="${y}" r="${r}" fill="${C.ok}"/><path d="M${x - r * .45} ${y + r * .05}l${r * .3} ${r * .35} ${r * .6} -${r * .7}" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>`;
const xmarc = (x, y, r = 12) =>
  `<circle cx="${x}" cy="${y}" r="${r}" fill="${C.bad}"/><path d="M${x - r * .4} ${y - r * .4}l${r * .8} ${r * .8}M${x + r * .4} ${y - r * .4}l-${r * .8} ${r * .8}" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/>`;
const balao = (x, y, t, tom = 'n') => {
  const ls = String(t).split('\n'), w = Math.max(...ls.map(l => l.length)) * 6.6 + 18, h = ls.length * 15 + 10;
  const f = {n: '#fff', bad: C.badBg, ok: C.okBg, amber: C.amberBg}[tom], s = {n: C.mut, bad: C.bad, ok: C.ok, amber: C.amber}[tom];
  return `<rect x="${x - w / 2}" y="${y - h / 2}" width="${w}" height="${h}" rx="9" fill="${f}" stroke="${s}" stroke-width="1.8"/>` +
    ls.map((l, i) => `<text x="${x}" y="${y - h / 2 + 17 + i * 15}" text-anchor="middle" font-size="12" font-weight="600" fill="${C.ink}">${esc(l)}</text>`).join('');
};
const seta = (x1, y1, x2, y2, tom = 'n', l) => {
  const cor = {n: C.mut, bad: C.bad, ok: C.ok}[tom];
  return `<path d="M${x1} ${y1}L${x2} ${y2}" stroke="${cor}" stroke-width="2.5" ${tom === 'bad' ? 'stroke-dasharray="6 4"' : ''} marker-end="url(#pt-${tom})"/>` +
    (l ? balao((x1 + x2) / 2, (y1 + y2) / 2 - 18, l, tom) : '');
};
const moldura = (tom, ...p) =>
  `<svg viewBox="0 0 420 210" role="img" aria-hidden="true" style="width:100%;height:auto;display:block"><rect x="1.5" y="1.5" width="417" height="207" rx="4" fill="#fff" stroke="${tom === 'bad' ? C.bad : C.ok}" stroke-width="3"/>${p.join('')}</svg>`;

/* cenas por regra: a = como esta hoje, d = como deveria ficar, fa/fd = frases */
const ILUS = {};
const def = (ids, e) => ids.forEach(id => ILUS[id] = e);

def(['DC001', 'DC003'], {
  a: [pessoa(55, 90, 'Cliente'), seta(88, 90, 322, 90, 'bad', 'senha: 1234'), invasor(210, 152, 'Quem estiver no caminho'), olho(210, 122), servidor(365, 90, 'Servidor')],
  d: [pessoa(55, 90, 'Cliente'), seta(88, 90, 322, 90, 'ok', 'dados embaralhados (HTTPS)'), invasor(210, 152, 'Só vê ruído'), xmarc(210, 122), servidor(365, 90, 'Servidor')],
  fa: 'Quem estiver no caminho consegue ler a senha.', fd: 'Com HTTPS, o que passa vira texto embaralhado.'});
def(['DC002'], {
  a: [invasor(60, 90, 'Qualquer pessoa'), seta(95, 90, 200, 90, 'bad'), porta(250, 90, true, 'Sem tranca'), servidor(350, 90, 'n8n (painel)')],
  d: [invasor(60, 90, 'Qualquer pessoa'), xmarc(150, 90), porta(250, 90, false, 'Com login'), servidor(350, 90, 'n8n (painel)')],
  fa: 'Sem conta de dono, qualquer um entra e assume o painel.', fd: 'Com conta de dono e senha, só quem tem a chave entra.'});
def(['DC004'], {
  a: [invasor(50, 100, 'Invasor'), seta(82, 100, 160, 100, 'bad'), servidor(200, 100, 'WAHA'), seta(235, 100, 282, 100, 'bad'), celular(320, 100, 'WhatsApp da empresa'), balao(330, 34, 'Mensagem falsa em\nnome da empresa', 'bad')],
  d: [invasor(50, 100, 'Invasor'), xmarc(120, 100), servidor(200, 100, 'WAHA'), seta(235, 100, 282, 100, 'ok'), celular(320, 100, 'WhatsApp da empresa'), balao(200, 40, 'Exige chave de API', 'ok')],
  fa: 'Sem chave de API, qualquer um usa o WhatsApp da empresa.', fd: 'Com chave de API, só o sistema autorizado envia mensagens.'});
def(['DC006'], {
  a: [caixa(70, 100, 'sistema\n(latest)'), balao(70, 50, 'segunda: funciona', 'ok'), seta(112, 100, 248, 100, 'n', 'atualiza sozinho'), caixa(290, 100, 'sistema\n(latest)', C.bad, C.badBg), balao(290, 50, 'terça: quebrou', 'bad'), alerta(335, 78)],
  d: [caixa(70, 100, 'sistema\n(v1.2)', C.ok, C.okBg), cadeado(103, 82, false, C.ok), balao(70, 50, 'versão fixa', 'ok'), seta(112, 100, 248, 100, 'ok', 'você decide'), caixa(290, 100, 'sistema\n(v1.3)', C.ok, C.okBg), balao(290, 50, 'atualizado e testado', 'ok')],
  fa: 'Hoje funciona, amanhã uma atualização pode quebrar tudo.', fd: 'Com versão fixa, você atualiza só quando testar.'});
def(['DC007'], {
  a: [servidor(100, 95, 'Servidor com\na sessão'), chave(100, 50), seta(270, 95, 140, 95, 'bad', 'copia'), invasor(310, 95, 'Copia o volume'), chave(310, 50)],
  d: [servidor(100, 95, 'Servidor com\na sessão'), cadeado(100, 50, false, C.ok), xmarc(210, 95), invasor(310, 95, 'Sem acesso')],
  fa: 'Quem copiar a sessão usa o WhatsApp da empresa sem senha.', fd: 'Com acesso restrito e backup criptografado, a cópia não serve.'});
const SEGREDOS = {
  a: [papel(95, 100, 'Código no repositório'), balao(95, 40, 'senha=abc123', 'bad'), seta(285, 100, 135, 100, 'bad', 'lê a senha'), invasor(315, 100, 'Qualquer pessoa\ncom acesso')],
  d: [papel(95, 100, 'Código no repositório'), balao(95, 40, 'senha=${SENHA}', 'ok'), seta(132, 100, 270, 100, 'ok', 'busca no cofre'), cofre(310, 100, '.env (fora do Git)')],
  fa: 'A senha escrita no arquivo vai junto para o repositório.', fd: 'A senha fica num cofre (.env) que não vai para o repositório.'};
def(['DC005', 'N8N008', 'SEC001', 'ST001', 'ST002'], SEGREDOS);
def(['N8N001'], {
  a: [robo(45, 50), robo(45, 105), robo(45, 160, 'robôs'), seta(80, 105, 145, 105, 'bad'), papel(172, 105, 'Formulário'), seta(205, 105, 305, 105, 'bad', '1000 pedidos'), pessoa(360, 95, 'Operador'), alerta(360, 48)],
  d: [robo(45, 50), robo(45, 105), robo(45, 160, 'robôs'), xmarc(105, 105), papel(172, 105, 'Formulário\ncom captcha'), seta(205, 105, 305, 105, 'ok', 'só pessoas'), pessoa(360, 95, 'Operador', C.ok)],
  fa: 'Robôs podem enviar milhares de pedidos falsos.', fd: 'Captcha e limite barram os robôs; clientes passam.'});
def(['N8N002'], {
  a: [invasor(50, 100, 'Invasor'), balao(130, 52, '<a href=golpe>', 'bad'), seta(82, 100, 150, 100, 'bad'), papel(182, 100, 'Formulário'), seta(215, 100, 265, 100, 'bad'), envelope(310, 90, 'E-mail do operador'), balao(330, 150, '[Clique aqui]\n(link falso)', 'bad')],
  d: [invasor(50, 100, 'Invasor'), balao(130, 52, '<a href=golpe>', 'bad'), seta(82, 100, 150, 100, 'n'), papel(182, 100, 'Formulário'), seta(215, 100, 265, 100, 'ok'), envelope(310, 90, 'E-mail do operador'), balao(330, 150, '<a href=golpe>\n(só texto)', 'ok')],
  fa: 'O texto digitado vira botão ou link falso dentro do e-mail.', fd: 'O texto aparece como texto comum, sem efeito.'});
def(['N8N003', 'PY002'], {
  a: [pessoa(55, 100, 'Cliente'), balao(55, 48, 'CEP: abc#!', 'bad'), seta(88, 100, 170, 100, 'bad'), engrenagem(205, 100, 'Sistema'), seta(238, 100, 300, 100, 'bad'), papel(345, 100, 'Pedido perdido', C.bad), xmarc(365, 66)],
  d: [pessoa(55, 100, 'Cliente'), balao(55, 48, 'CEP: abc#!', 'bad'), seta(88, 100, 170, 100, 'n'), escudo(205, 100, 'Só aceita 8 números'), seta(238, 100, 290, 100, 'ok'), balao(350, 100, 'CEP inválido,\ntente de novo', 'ok')],
  fa: 'Um CEP estranho quebra o processo e o pedido se perde.', fd: 'O sistema confere o formato e pede de novo.'});
def(['N8N004', 'PY001', 'PY003'], {
  a: [engrenagem(70, 100, 'Seu sistema'), seta(105, 100, 180, 100, 'n', 'espera...'), nuvem(215, 100, 'Serviço fora do ar', {c: C.bad, f: C.badBg}), relogio(345, 100, 'sem fim', C.bad)],
  d: [engrenagem(70, 100, 'Seu sistema'), seta(105, 100, 180, 100, 'n', 'espera 10 s'), nuvem(215, 100, 'Serviço fora do ar'), relogio(350, 62, '', C.ok), balao(350, 118, 'Desiste e avisa:\ntente mais tarde', 'ok')],
  fa: 'Se o serviço não responde, seu sistema espera para sempre.', fd: 'Com limite de tempo, ele desiste e avisa.'});
def(['N8N010'], {
  a: [pessoa(50, 95, 'Quem pede'), seta(80, 95, 120, 95, 'n'), papel(150, 95, 'Formulário\nsem aviso'), seta(180, 95, 305, 95, 'bad', 'nome e endereço'), pessoa(350, 95, 'Destinatário', C.mut), balao(335, 36, 'Por que meus dados\nestão aí?', 'bad')],
  d: [pessoa(50, 95, 'Quem pede'), seta(80, 95, 120, 95, 'n'), papel(150, 95, 'Formulário\ncom aviso'), balao(150, 34, 'Usamos para a entrega.\nGuardamos por 12 meses.', 'ok'), seta(180, 95, 305, 95, 'ok'), pessoa(350, 95, 'Destinatário', C.ok), checkc(380, 62)],
  fa: 'Pessoas têm dados coletados sem saber para quê.', fd: 'Um aviso curto explica o motivo e o prazo.'});
def(['N8N005'], {
  a: [planilha(105, 100, 'Planilha'), balao(105, 45, 'cresce sem parar', 'bad'), seta(142, 100, 240, 100, 'bad'), invasor(310, 100, 'Vazamento ou\nacesso indevido')],
  d: [planilha(105, 100, 'Planilha'), cal(290, 100, '1 ano'), seta(142, 100, 262, 100, 'ok', 'apaga antigos'), escudo(375, 100, 'Menos dados\nem risco')],
  fa: 'Dados de clientes ficam guardados para sempre.', fd: 'Dados antigos são apagados depois de um prazo.'});
def(['N8N006'], {
  a: [nuvem(105, 100, 'Repositório público'), balao(100, 36, 'e-mail e planilha\nvisíveis', 'bad'), seta(145, 100, 255, 100, 'bad', 'qualquer um lê'), invasor(315, 100, 'Golpista')],
  d: [nuvem(105, 100, 'Repositório público'), balao(100, 42, 'dados de exemplo', 'ok'), seta(145, 100, 255, 100, 'n', 'nada útil'), invasor(315, 100, 'Golpista')],
  fa: 'Dados reais da operação ficam à vista de todos.', fd: 'No repositório ficam só dados de exemplo.'});
def(['N8N011'], {
  a: [invasor(50, 100, 'Invasor'), balao(60, 50, '=ENVIAR(dados)', 'bad'), seta(82, 100, 150, 100, 'bad'), planilha(185, 100, 'Planilha'), seta(218, 100, 305, 100, 'bad', 'vaza dados'), nuvem(355, 100, 'Fora', {c: C.bad, f: C.badBg})],
  d: [invasor(50, 100, 'Invasor'), balao(60, 50, '=ENVIAR(dados)', 'bad'), seta(82, 100, 150, 100, 'n'), planilha(185, 100, 'Planilha'), seta(218, 100, 270, 100, 'ok'), balao(335, 100, 'só texto,\nsem efeito', 'ok')],
  fa: 'Um texto que começa com = pode virar fórmula e vazar dados.', fd: 'Guardado como texto puro, não executa nada.'});
def(['N8N012'], {
  a: [papel(60, 100, 'Pedido'), seta(92, 100, 170, 100, 'n'), engrenagem(205, 100, 'Fluxo'), xmarc(205, 62), seta(238, 100, 295, 100, 'bad', 'falhou'), balao(360, 100, 'Pedido sumiu.\nNinguém sabe.', 'bad')],
  d: [papel(60, 100, 'Pedido'), seta(92, 100, 170, 100, 'n'), engrenagem(205, 100, 'Fluxo'), alerta(205, 62, C.amber), seta(238, 100, 290, 100, 'ok'), pessoa(340, 90, 'Operador avisado', C.ok)],
  fa: 'Se algo falha no meio, o pedido some sem ninguém saber.', fd: 'A falha gera um alerta e o pedido fica guardado.'});
def(['N8N013'], {
  a: [papel(110, 100, 'Tabela de preços'), balao(110, 45, 'R$ 0 em tudo', 'bad'), seta(145, 100, 255, 100, 'bad'), pessoa(320, 100, 'Cliente'), balao(320, 45, 'Frete: R$ 0', 'bad')],
  d: [papel(110, 100, 'Tabela de preços'), balao(110, 45, 'R$ 25 | R$ 40 | R$ 80', 'ok'), seta(145, 100, 255, 100, 'ok'), pessoa(320, 100, 'Cliente', C.ok), balao(320, 45, 'Frete: R$ 25', 'ok')],
  fa: 'Todos os preços valem zero: todo pedido sai de graça.', fd: 'Com os preços preenchidos, o valor sai certo.'});
def(['X001'], {
  a: [celular(60, 100, 'WhatsApp'), seta(95, 100, 180, 100, 'bad', 'mensagem'), parede(217, 100, 'Porta não existe'), servidor(352, 100, 'n8n')],
  d: [celular(60, 100, 'WhatsApp'), seta(95, 100, 180, 100, 'ok', 'mensagem'), porta(217, 100, false, 'Webhook'), balao(217, 40, 'confere quem chamou', 'ok'), seta(242, 100, 315, 100, 'ok'), servidor(352, 100, 'n8n')],
  fa: 'As mensagens batem numa parede: o destino ainda não existe.', fd: 'Com o webhook criado e conferindo a origem, a mensagem chega.'});
def(['ST003'], {
  d: [pessoa(55, 100, 'Cliente'), papel(150, 100, 'Pedido completo'), seta(185, 100, 290, 100, 'ok', 'rua e cidade'), nuvem(350, 100, 'Serviço de mapa')],
  fd: 'O serviço de mapa recebe só rua e cidade, sem nome nem número.'});
def(['ST004'], {
  d: [engrenagem(70, 100, 'Seu sistema'), seta(105, 100, 180, 100, 'ok'), relogio(215, 100, '1 por segundo', C.ok), seta(245, 100, 305, 100, 'ok'), nuvem(350, 100, 'Serviço de mapa')],
  fd: 'O sistema espera 1 segundo entre consultas e respeita o limite.'});
const ILUS_PADRAO = {
  a: [servidor(150, 100, 'Seu sistema', {c: C.bad}), alerta(195, 62)],
  d: [servidor(150, 100, 'Seu sistema'), escudo(250, 100, 'Protegido')],
  fa: 'Ponto de atenção encontrado.', fd: 'Depois de corrigido, o risco some.'};

function ilustra(id, sev, grande) {
  const e = ILUS[id] || ILUS_PADRAO, soBom = sev === 'ok' || !e.a;
  const fig = (tom, rot, cls, partes, frase) =>
    `<figure class="fig ${cls}"><div class="rot ${cls}">${rot}</div>${moldura(tom, ...partes)}<figcaption>${esc(frase)}</figcaption></figure>`;
  return `<div class="ilus${grande ? ' g' : ''}${soBom ? ' um' : ''}">` +
    (soBom ? '' : fig('bad', 'Como está hoje', 'ruim', e.a, e.fa)) +
    fig('ok', soBom ? 'Já está assim' : 'Como deveria ficar', 'bom', e.d, e.fd) + '</div>';
}
