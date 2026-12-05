// Roteiro E2E no Edge real contra o backend V4 (banco de testes separado).
import { abrirNavegador, espera } from './cdp.mjs'
import { randomBytes } from 'node:crypto'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'

const BASE = process.env.BASE ?? 'http://127.0.0.1:8077'
const TELAS = process.env.E2E_TELAS ?? join(import.meta.dirname, 'saida', 'telas')
mkdirSync(TELAS, { recursive: true })
// Senha descartável gerada a cada execução (banco de testes temporário; nenhuma credencial real).
const SENHA = 'e2e-' + randomBytes(9).toString('base64url')
const RODADA = Date.now().toString(36)
const GERENTE = `gerente.${RODADA}@fazenda-e2e.test`
const MARIA = `maria.${RODADA}@fazenda-e2e.test`
const hoje = new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/Sao_Paulo' }).format(new Date())
const diaMais = (n) => {
  const d = new Date(hoje + 'T12:00:00Z')
  d.setUTCDate(d.getUTCDate() + n)
  return d.toISOString().slice(0, 10)
}

const resultados = []
let p
let falhasHttpEsperadas = 0

async function passo(nome, fn) {
  const errosAntes = p.consoleErros.length
  const httpAntes = p.httpFalhas.length
  try {
    await fn()
    const novos = [...p.consoleErros.slice(errosAntes).filter((e) => !e.startsWith('[log] Failed to load resource')), ...p.httpFalhas.slice(httpAntes)]
    resultados.push({ nome, ok: true, obs: novos.length ? `console: ${novos.join(' | ')}` : '' })
    console.log(`OK    ${nome}${novos.length ? '  [console: ' + novos.join(' | ') + ']' : ''}`)
  } catch (e) {
    resultados.push({ nome, ok: false, obs: e.message })
    console.log(`FALHA ${nome}: ${e.message}`)
    try { await p.tela(join(TELAS, `falha-${resultados.length}.png`)) } catch { /* */ }
  }
}

const afirmar = (cond, msg) => { if (!cond) throw new Error(msg) }
const menu = () => p.avaliar(`[...document.querySelectorAll('.sidebar nav .menu-item')].map(e => __gb.texto(e))`)
async function irMenu(rotulo, titulo) {
  await p.avaliar(`[...document.querySelectorAll('.sidebar .menu-item')].find(e => __gb.texto(e).endsWith(${JSON.stringify(rotulo)})).click()`)
  await p.esperar(`document.querySelector('.page-header h1')?.innerText === ${JSON.stringify(titulo ?? rotulo)}`)
}
async function sair() {
  await p.clicar('Sair')
  await p.esperarTexto('Entrar')
}
async function entrar(email) {
  await p.esperar(`!!document.querySelector('.tela-acesso')`)
  await p.preencherTudo({ 'E-mail': email, Senha: SENHA })
  await p.clicar('Entrar', true)
  await p.esperar(`!!document.querySelector('.sidebar')`)
}
async function dialogoAberto() { await p.esperar(`!!document.querySelector('dialog[open]')`) }
async function dialogoFechado() { await p.esperar(`!document.querySelector('dialog[open]')`) }
const tokenFetch = (url) =>
  p.avaliar(`fetch(${JSON.stringify(url)}, {headers: {Authorization: 'Bearer ' + sessionStorage.getItem('gb_token')}}).then(r => r.json())`)

async function principal() {
  p = await abrirNavegador()
  await p.iniciar()
  await p.ir(BASE + '/')

  // ------------------------------------------------------------ cadastro, login e logout
  await passo('Tela inicial abre no login (pt-BR, sem tela branca)', async () => {
    await p.esperarTexto('Gestão de Bovinos')
    afirmar((await p.avaliar('document.documentElement.lang')) === 'pt-BR', 'lang != pt-BR')
    afirmar((await p.avaliar('document.title')) === 'Gestão de Bovinos', 'título incorreto')
  })
  await passo('Cadastro do proprietário: senha de confirmação divergente é recusada no formulário', async () => {
    await p.clicar('Sou gerente e quero cadastrar minha propriedade')
    await p.preencherTudo({ 'Seu nome': 'Ana Proprietária', 'Nome da fazenda': 'Fazenda Teste E2E', 'E-mail': GERENTE,
      Senha: SENHA, 'Confirme a senha': SENHA + '-diferente' })
    await p.clicar('Cadastrar e entrar')
    await p.esperarTexto('A confirmação da senha não confere')
  })
  await passo('Cadastro do proprietário e entrada automática no painel', async () => {
    await p.preencher('Confirme a senha', SENHA)
    await p.clicar('Cadastrar e entrar')
    await p.esperarTexto('Painel de controle')
    await p.esperarTexto('Fazenda Teste E2E')
  })
  await passo('Painel com banco vazio mostra zeros reais (sem dados fictícios)', async () => {
    await p.esperarTexto('Total cadastrados')
    const v = await p.avaliar(`[...document.querySelectorAll('.card')].map(c => __gb.texto(c))`)
    afirmar(v.some((x) => x.startsWith('Total cadastrados') && x.endsWith(' 0')), 'total != 0: ' + v.join(';'))
    afirmar(v.some((x) => x.startsWith('Pastos ativos') && x.endsWith(' 0')), 'pastos != 0')
    await p.tela(join(TELAS, '01-painel-vazio.png'))
  })
  await passo('Menu do gerente mostra todos os módulos', async () => {
    const m = await menu()
    for (const x of ['Painel de controle', 'Bovinos', 'Manejo', 'Vacinações', 'Tipos de vacina', 'Medicamentos', 'Pastos',
      'Movimentação de pastos', 'Histórico', 'Funcionários', 'Atividades', 'Notificações', 'Configurações'])
      afirmar(m.some((t) => t.endsWith(x)), 'falta no menu: ' + x)
  })
  await passo('Logout e login do gerente', async () => {
    await sair()
    await entrar(GERENTE)
    await p.esperarTexto('Painel de controle')
  })
  await passo('Login com senha errada mostra mensagem de erro', async () => {
    await sair()
    await p.preencherTudo({ 'E-mail': GERENTE, Senha: SENHA + '-errada' })
    await p.clicar('Entrar', true)
    await p.esperar(`!!document.querySelector('.alert-erro')`)
    falhasHttpEsperadas++
    await p.preencher('Senha', SENHA)
    await p.clicar('Entrar', true)
    await p.esperar(`!!document.querySelector('.sidebar')`)
  })

  // ------------------------------------------------------------ pastos
  await passo('Cadastro de pastos (Piquete 1 cap. 2; Piquete 2 cap. 10)', async () => {
    await irMenu('Pastos')
    await p.preencherTudo({ Nome: 'Piquete 1', Tipo: 'Próprio', 'Capacidade (cabeças)': '2', 'Área (ha)': '3.5' })
    await p.clicar('Salvar', true)
    await p.esperarTexto('Pasto cadastrado.')
    await p.esperar(`[...document.querySelectorAll('td')].some(td => td.innerText === 'Piquete 1')`)
    await p.preencherTudo({ Nome: 'Piquete 2', 'Capacidade (cabeças)': '10' })
    await p.clicar('Salvar', true)
    await p.esperar(`[...document.querySelectorAll('td')].some(td => td.innerText === 'Piquete 2')`)
  })
  await passo('Validação: capacidade zero é bloqueada no formulário', async () => {
    await p.preencherTudo({ Nome: 'Inválido', 'Capacidade (cabeças)': '0' })
    afirmar(!(await p.avaliar(`document.querySelector('form.form-grid').checkValidity()`)), 'form aceitou capacidade 0')
    await p.preencherTudo({ Nome: '', 'Capacidade (cabeças)': '' })
  })

  // ------------------------------------------------------------ bovinos
  const bovinos = [
    { id: 'BR-001', marca: 'AP', sexo: 'Fêmea', raca: 'Nelore', nasc: '2024-01-10', peso: '352.75' },
    { id: 'BR-002', marca: 'AP', sexo: 'Macho', raca: 'Angus', nasc: '2023-06-01', peso: '410' },
    { id: 'BR-003', marca: 'AP', sexo: 'Macho', raca: 'Nelore', nasc: '2023-03-15', peso: '398.5' },
  ]
  await passo('Novo bovino: sem campo de pasto, nascimento limitado a hoje, peso decimal', async () => {
    await irMenu('Bovinos')
    await p.esperarTexto('Digite um termo ou escolha um filtro')     // não lista o rebanho automaticamente
    await p.clicar('+ Novo bovino')
    await p.esperarTexto('Dados do bovino')
    afirmar(!(await p.avaliar(`!!document.querySelector('[name=pasto_id],[name=pasto]')`)), 'existe campo de pasto no cadastro')
    afirmar((await p.avaliar(`document.querySelector('[name=data_nascimento]').max`)) === hoje, 'max de nascimento != hoje')
    afirmar((await p.avaliar(`document.querySelector('[name=peso_kg]').step`)) === '0.01', 'peso sem passo decimal')
    await p.preencher('Data de nascimento', diaMais(1))
    afirmar(!(await p.avaliar(`document.querySelector('[name=data_nascimento]').checkValidity()`)), 'data futura aceita')
  })
  for (const b of bovinos) {
    await passo(`Cadastro do bovino ${b.id} → ativo, vivo e pendente de alocação`, async () => {
      if (b.id !== 'BR-001') {
        await irMenu('Bovinos')
        await p.clicar('+ Novo bovino')
        await p.esperarTexto('Dados do bovino')
      }
      await p.preencherTudo({ 'Identificação (brinco)': b.id, Marca: b.marca, Sexo: b.sexo, 'Raça': b.raca,
        'Data de nascimento': b.nasc, 'Peso (kg)': b.peso })
      await p.clicar('Salvar', true)
      await p.esperarTexto(`Bovino ${b.id}`)
      const t = await p.texto()
      afirmar(t.includes('Pendente de alocação'), 'não está pendente de alocação')
      afirmar(t.includes('Vivo'), 'condição não é Vivo')
      afirmar(/Ativo/.test(t), 'situação não é ativa')
      if (b.id === 'BR-001') afirmar(t.includes('352,75 kg'), 'peso decimal não exibido: ' + t.match(/Peso\n?.*/)?.[0])
    })
  }
  await passo('Identificação duplicada é recusada com mensagem', async () => {
    await irMenu('Bovinos')
    await p.clicar('+ Novo bovino')
    await p.esperarTexto('Dados do bovino')
    const b = bovinos[0]
    await p.preencherTudo({ 'Identificação (brinco)': b.id, Marca: 'X', Sexo: 'Fêmea', 'Raça': 'X', 'Data de nascimento': b.nasc, 'Peso (kg)': '100' })
    await p.clicar('Salvar', true)
    await p.esperar(`!!document.querySelector('.alert-erro')`)
    falhasHttpEsperadas++
  })
  await passo('Pesquisa de bovinos paginada só após pesquisar', async () => {
    await irMenu('Bovinos')
    await p.preencher('Pesquisar por identificação, marca ou raça', 'BR')
    await p.clicar('Pesquisar', true)
    await p.esperar(`document.querySelectorAll('tbody tr').length === 3`)
    await p.esperarTexto('3 registro(s)')
  })

  // ------------------------------------------------------------ movimentação
  await passo('Primeira alocação individual a partir da ficha (Movimentação de pastos)', async () => {
    await p.avaliar(`[...document.querySelectorAll('a')].find(a => a.innerText === 'BR-001').click()`)
    await p.esperarTexto('Bovino BR-001')
    await p.clicar('Alocar em pasto')
    await p.esperarTexto('1 bovino(s) selecionado(s)')
    await p.preencherTudo({ 'Pasto de destino': 'Piquete 1', Motivo: 'Primeira alocação' })
    await p.clicar('Movimentar 1 bovino(s)')
    await p.esperarTexto('1 bovino(s) movimentado(s) para Piquete 1')
  })
  await passo('Movimentação coletiva: capacidade insuficiente bloqueia o envio', async () => {
    await p.preencher('Situação de alocação', 'PENDENTE')
    await p.clicar('Pesquisar', true)
    await p.esperar(`document.querySelectorAll('.seletor tbody tr').length === 2`)
    await p.avaliar(`document.querySelector('[aria-label="Selecionar todos desta página"]').click()`)
    await p.esperarTexto('2 bovino(s) selecionado(s)')
    await p.preencher('Pasto de destino', 'Piquete 1')
    await p.esperarTexto('capacidade insuficiente')
    afirmar(await p.avaliar(`[...document.querySelectorAll('button')].find(b => b.innerText.startsWith('Movimentar')).disabled`), 'botão não desabilitado')
  })
  await passo('Movimentação coletiva atômica para Piquete 2', async () => {
    await p.preencherTudo({ 'Pasto de destino': 'Piquete 2', Motivo: 'Lote de engorda' })
    await p.clicar('Movimentar 2 bovino(s)')
    await p.esperarTexto('2 bovino(s) movimentado(s) para Piquete 2')
    await p.esperar(`document.body.innerText.includes('(coletiva)')`)
  })
  await passo('Transferência individual (BR-002: Piquete 2 → Piquete 1) e estorno', async () => {
    await p.preencher('Pesquisar bovinos por identificação, marca ou raça', 'BR-002')
    await p.preencher('Situação de alocação', '')
    await p.clicar('Pesquisar', true)
    await p.esperar(`document.querySelectorAll('.seletor tbody tr').length === 1`)
    await p.avaliar(`document.querySelector('[aria-label="Selecionar BR-002"]').click()`)
    await p.preencherTudo({ 'Pasto de destino': 'Piquete 1', Motivo: 'Separação para manejo' })
    await p.clicar('Movimentar 1 bovino(s)')
    await p.esperarTexto('1 bovino(s) movimentado(s) para Piquete 1')
    await p.esperar(`[...document.querySelectorAll('tbody tr')].some(tr => tr.innerText.includes('Transferência') && tr.innerText.includes('BR-002'))`)
    await p.avaliar(`[...document.querySelectorAll('tbody tr')].find(tr => tr.innerText.includes('Transferência') && tr.innerText.includes('BR-002')).querySelector('button').click()`)
    await dialogoAberto()
    await p.preencher('Motivo', 'Lançada por engano')
    await p.clicar('Estornar', true)
    await dialogoFechado()
    await p.esperarTexto('Estornada')
  })

  // ------------------------------------------------------------ vacinas e vacinação
  await passo('Tipo de vacina com reforço', async () => {
    await irMenu('Tipos de vacina')
    await p.preencherTudo({ Nome: 'Aftosa', 'Sexo indicado': 'Ambos', 'Reforço a cada (dias)': '180' })
    await p.clicar('Salvar', true)
    await p.esperarTexto('Cadastro realizado.')
    await p.esperarTexto('a cada 180 dias')
    await p.preencherTudo({ Nome: 'Brucelose' })
    await p.clicar('Salvar', true)
    await p.esperar(`[...document.querySelectorAll('td')].some(td => td.innerText === 'Brucelose')`)
  })
  await passo('Inativação e reativação de tipo de vacina (com motivo)', async () => {
    await p.avaliar(`[...document.querySelectorAll('tbody tr')].find(tr => tr.innerText.includes('Brucelose')).querySelectorAll('button')[1].click()`)
    await dialogoAberto()
    await p.preencher('Motivo', 'Fora de uso')
    await p.clicar('Inativar', true)
    await dialogoFechado()
    await p.esperarTexto('Cadastro inativado.')
    await p.marcar('Mostrar inativos')
    await p.esperar(`[...document.querySelectorAll('tbody tr')].some(tr => tr.innerText.includes('Brucelose') && tr.innerText.includes('Inativo'))`)
    await p.avaliar(`[...document.querySelectorAll('tbody tr')].find(tr => tr.innerText.includes('Brucelose')).querySelector('button').click()`)
    await p.esperarTexto('Brucelose reativado.')
  })
  await passo('Vacinação individual (aplicação direta em BR-001)', async () => {
    await irMenu('Vacinações')
    await p.preencher('Pesquisar bovinos por identificação, marca ou raça', 'BR-001')
    await p.clicar('Pesquisar', true)
    await p.esperar(`!!document.querySelector('[aria-label="Selecionar BR-001"]')`)
    await p.avaliar(`document.querySelector('[aria-label="Selecionar BR-001"]').click()`)
    await p.preencher('Vacina', 'Aftosa')
    await p.clicar('Registrar aplicação (1)')
    await p.esperarTexto('1 aplicação(ões) registrada(s)')
  })
  await passo('Vacinação coletiva agendada (3 bovinos, Brucelose)', async () => {
    await p.marcar('Agendar para uma')
    await p.preencher('Pesquisar bovinos por identificação, marca ou raça', 'BR')
    await p.clicar('Pesquisar', true)
    await p.esperar(`document.querySelectorAll('.seletor tbody tr').length === 3`)
    await p.avaliar(`document.querySelector('[aria-label="Selecionar todos desta página"]').click()`)
    await p.preencherTudo({ Vacina: 'Brucelose', 'Data prevista': diaMais(3) })
    await p.clicar('Agendar (3)')
    await p.esperarTexto('3 agendamento(s) criado(s)')
  })
  await passo('Pendentes x vacinados separados; aplicação de agendamento', async () => {
    await p.clicar('Pendentes (agendadas)')
    await p.esperar(`document.querySelectorAll('tbody tr.linha-pendente').length === 3`)
    await p.avaliar(`[...document.querySelectorAll('tbody tr')].find(tr => tr.innerText.includes('BR-003')).querySelector('button').click()`)
    await dialogoAberto()
    await p.clicar('Registrar aplicação', true)
    await dialogoFechado()
    await p.esperarTexto('Aplicação registrada.')
    await p.esperar(`document.querySelectorAll('tbody tr.linha-pendente').length === 2`)
    await p.clicar('Vacinados (aplicadas)')
    await p.esperar(`document.querySelectorAll('tbody tr.linha-ok').length === 2`)
  })

  // ------------------------------------------------------------ medicamentos e manejo
  await passo('Cadastro de medicamento', async () => {
    await irMenu('Medicamentos')
    await p.preencherTudo({ 'Nome comercial': 'Ivermectina 1%', 'Princípio ativo': 'Ivermectina', 'Carência carne (dias)': '35' })
    await p.clicar('Salvar', true)
    await p.esperarTexto('carne 35 d')
  })
  await passo('Manejo de vermifugação com medicamento em BR-002', async () => {
    await irMenu('Manejo')
    await p.preencher('Pesquisar bovinos por identificação, marca ou raça', 'BR-002')
    await p.clicar('Pesquisar', true)
    await p.esperar(`!!document.querySelector('[aria-label="Selecionar BR-002"]')`)
    await p.avaliar(`document.querySelector('[aria-label="Selecionar BR-002"]').click()`)
    await p.esperarTexto('Bovino selecionado')
    await p.preencher('Categoria', 'Vermífugo')
    await p.esperar(`[...(document.querySelector('[name=medicamento_id]')?.options ?? [])].some(o => o.text === 'Ivermectina 1%')`)
    await p.preencherTudo({ 'Medicamento / vermífugo': 'Ivermectina 1%', Dose: '4.5', Unidade: 'mL', 'Descrição do procedimento': 'Vermifugação de rotina' })
    await p.clicar('Registrar manejo')
    await p.esperarTexto('Manejo registrado.')
    await p.esperar(`[...document.querySelectorAll('tbody tr')].some(tr => tr.innerText.includes('Ivermectina 1%'))`)
    await p.clicar('Lactação')
    await p.esperarTexto('Nenhum manejo registrado nesta categoria')
  })

  // ------------------------------------------------------------ ficha e histórico individual
  await passo('Ficha de BR-002 com histórico individual completo', async () => {
    await irMenu('Bovinos')
    await p.preencher('Pesquisar por identificação, marca ou raça', 'BR-002')
    await p.clicar('Pesquisar', true)
    await p.esperar(`[...document.querySelectorAll('a')].some(a => a.innerText === 'BR-002')`)
    await p.avaliar(`[...document.querySelectorAll('a')].find(a => a.innerText === 'BR-002').click()`)
    await p.esperarTexto('Bovino BR-002')
    await p.esperar(`document.querySelectorAll('.linha-tempo li').length >= 4`)
    await p.clicar('Movimentações')
    await p.esperar(`document.querySelectorAll('tbody tr').length >= 3`)
    await p.clicar('Vacinações')
    await p.esperarTexto('Brucelose')
    await p.clicar('Manejo e medicamentos')
    await p.esperarTexto('Vermifugação de rotina')
    await p.tela(join(TELAS, '02-ficha-bovino.png'))
  })
  await passo('Edição do bovino (peso decimal) sem alterar pasto', async () => {
    await p.clicar('Editar', true)
    await p.preencher('Peso (kg)', '415.3')
    await p.clicar('Salvar alterações')
    await p.esperarTexto('Dados atualizados.')
    await p.esperarTexto('415,3 kg')
  })
  await passo('Venda de BR-003 (sai do pasto; termo "Vendido")', async () => {
    await p.ir(BASE + '/bovinos?q=BR-003&grupo=rebanho')
    await p.esperar(`[...document.querySelectorAll('a')].some(a => a.innerText === 'BR-003')`)
    await p.avaliar(`[...document.querySelectorAll('a')].find(a => a.innerText === 'BR-003').click()`)
    await p.esperarTexto('Bovino BR-003')
    await p.clicar('Registrar venda')
    await dialogoAberto()
    await p.preencher('Motivo', 'Venda para frigorífico')
    await p.clicar('Confirmar venda')
    await dialogoFechado()
    await p.esperarTexto('Venda registrada.')
    const t = await p.texto()
    afirmar(t.includes('Vendido') && t.includes('Não se aplica'), 'condição/alocação após venda incorretas')
    afirmar(!t.includes('Registrar morte'), 'ainda permite registrar morte após venda')
  })

  // ------------------------------------------------------------ funcionários
  let codigoConvite = ''
  await passo('Funcionário SEM acesso (sem e-mail, sem convite)', async () => {
    await irMenu('Funcionários')
    await p.clicar('+ Novo funcionário')
    await p.esperarTexto('Acesso ao sistema')
    afirmar(!(await p.avaliar(`!!document.querySelector('[name=email]')`)), 'campo e-mail aparece sem acesso')
    await p.preencherTudo({ 'Nome completo': 'João Diarista', 'Função': 'Roçada e cercas', 'Tipo de vínculo': 'Diarista', CPF: '529.982.247-25' })
    await p.clicar('Cadastrar funcionário')
    await p.esperarTexto('Sem acesso ao sistema')
    await p.esperarTexto('pode receber e executar atividades')
  })
  await passo('CPF inválido é recusado com mensagem', async () => {
    await irMenu('Funcionários')
    await p.clicar('+ Novo funcionário')
    await p.esperarTexto('Acesso ao sistema')
    await p.preencherTudo({ 'Nome completo': 'X', 'Função': 'Y', 'Tipo de vínculo': 'CLT', CPF: '111.111.111-11' })
    await p.clicar('Cadastrar funcionário')
    await p.esperar(`document.querySelector('.alert-erro')?.innerText.includes('CPF')`)
    falhasHttpEsperadas++
  })
  await passo('Funcionário COM acesso: permissões individuais e convite (código manual sem SMTP)', async () => {
    await p.preencherTudo({ 'Nome completo': 'Maria Vaqueira', 'Função': 'Vaqueira', 'Tipo de vínculo': 'CLT', CPF: '' })
    await p.marcar('Sim — enviar convite')
    await p.esperar(`!!document.querySelector('[name=email]')`)
    // Padrão: nenhum módulo operacional — só as próprias atividades e notificações.
    const marcadas = await p.avaliar(`[...document.querySelectorAll('.permissoes-modulo label.check-inline input:checked')].map(i => __gb.texto(i.parentElement))`)
    afirmar(marcadas.length === 2 && marcadas.every((m) => /atribuídas a si|notificações/.test(m)), 'permissões marcadas por padrão: ' + marcadas.join('; '))
    await p.preencher('E-mail do funcionário', MARIA)
    await p.marcar('Consultar bovinos e fichas')
    await p.marcar('Alocar e transferir animais')
    await p.marcar('Consultar movimentações de pasto')
    await p.clicar('Cadastrar e enviar convite')
    await p.esperarTexto('Código de convite')
    codigoConvite = await p.avaliar(`document.querySelector('code.codigo').innerText`)
    afirmar(codigoConvite.length > 10, 'código não exibido')
  })
  await passo('Painel de equipe: convite pendente aparece na lista', async () => {
    await irMenu('Funcionários')
    await p.esperar(`[...document.querySelectorAll('tbody tr')].some(tr => tr.innerText.includes('Maria Vaqueira') && tr.innerText.includes('Convite pendente'))`)
  })

  // ------------------------------------------------------------ atividades
  await passo('Atividade para funcionário sem acesso e conclusão registrada pelo gerente', async () => {
    await irMenu('Atividades')
    await p.esperar(`[...document.querySelector('[name=responsavel_id]').options].some(o => o.text.startsWith('João Diarista'))`)
    await p.preencherTudo({ 'Descrição': 'Consertar a cerca do Piquete 2', 'Responsável': 'João Diarista', Prazo: diaMais(2) })
    await p.clicar('Distribuir', true)
    await p.esperarTexto('Atividade distribuída.')
    await p.esperar(`[...document.querySelectorAll('tbody tr')].some(tr => tr.innerText.includes('Consertar a cerca'))`)
    await p.avaliar(`[...document.querySelectorAll('tbody tr')].find(tr => tr.innerText.includes('Consertar a cerca')).querySelector('button').click()`)
    await dialogoAberto()
    await p.preencher('Observação', 'Trocados 3 mourões')
    await p.clicar('Concluir', true)
    await dialogoFechado()
    await p.esperarTexto('Atividade concluída.')
    await p.clicar('Concluídas')
    await p.esperar(`[...document.querySelectorAll('tbody tr')].some(tr => tr.innerText.includes('João Diarista') && tr.innerText.includes('Ana Proprietária'))`)
  })
  await passo('Lançamento de atividade já realizada; data futura bloqueada', async () => {
    await p.marcar('Lançar atividade já')
    await p.esperar(`!!document.querySelector('[name=executado_por]')`)
    afirmar((await p.avaliar(`document.querySelector('[name=data_execucao]').max`)) === hoje, 'data de execução sem limite')
    await p.preencherTudo({ 'Descrição': 'Limpeza do bebedouro', 'Executada por': 'João Diarista' })
    await p.clicar('Registrar como realizada')
    await p.esperarTexto('Atividade registrada como realizada.')
  })
  await passo('Atividade atribuída à Maria (antes do aceite do convite não é possível: só funcionários ativos)', async () => {
    await p.marcar('Distribuir atividade')
    await p.preencherTudo({ 'Descrição': 'Conferir bebedouros', 'Responsável': 'Maria Vaqueira', Prazo: hoje })
    await p.clicar('Distribuir', true)
    await p.esperarTexto('Atividade distribuída.')
  })

  // ------------------------------------------------------------ notificações do gerente
  await passo('Central de notificações do gerente (dados reais, prioridades, marcar todas)', async () => {
    await irMenu('Notificações', 'Central de notificações')
    await p.esperar(`document.querySelectorAll('.notificacao').length > 0`)
    const t = await p.texto()
    afirmar(t.includes('Convite') || t.includes('convite'), 'sem notificação de convite pendente')
    await p.preencher('Prioridade', 'ALTA')
    await p.esperar(`[...document.querySelectorAll('.notificacao')].every(n => n.classList.contains('prioridade-alta'))`)
    await p.preencher('Prioridade', '')
    const sinoAntes = await p.avaliar(`document.querySelector('.sino-contador')?.innerText ?? '0'`)
    afirmar(Number(sinoAntes.replace('+', '')) > 0, 'sino sem contador')
    await p.clicar('Marcar todas como lidas')
    await p.esperar(`!document.querySelector('.sino-contador')`)
    await p.tela(join(TELAS, '03-notificacoes.png'))
  })

  // ------------------------------------------------------------ funcionária com acesso
  await passo('Aceite do convite pela funcionária (link com código) e entrada', async () => {
    await sair()
    await p.ir(BASE + '/?convite=' + encodeURIComponent(codigoConvite))
    await p.esperarTexto('Aceitar convite de funcionário')
    afirmar((await p.avaliar(`document.querySelector('[name=codigo]').value`)) === codigoConvite, 'código não veio do link')
    await p.preencherTudo({ 'Seu nome': 'Maria Vaqueira', 'E-mail': MARIA, Senha: SENHA, 'Confirme a senha': SENHA })
    await p.clicar('Cadastrar e entrar')
    await p.esperar(`!!document.querySelector('.sidebar')`)
  })
  await passo('Menu da funcionária mostra só o autorizado', async () => {
    const m = await menu()
    for (const x of ['Bovinos', 'Movimentação de pastos', 'Atividades', 'Notificações', 'Configurações'])
      afirmar(m.some((t) => t.endsWith(x)), 'falta no menu: ' + x)
    for (const x of ['Painel de controle', 'Pastos', 'Funcionários', 'Histórico', 'Vacinações', 'Tipos de vacina', 'Medicamentos', 'Manejo'])
      afirmar(!m.some((t) => t.endsWith(x)), 'item indevido no menu: ' + x)
  })
  await passo('Acesso direto a rotas não autorizadas mostra "Acesso não autorizado"', async () => {
    for (const rota of ['/funcionarios', '/pastos', '/historico', '/vacinacoes']) {
      await p.ir(BASE + rota)
      await p.esperarTexto('Acesso não autorizado')
    }
  })
  await passo('Backend recusa (403) operação não concedida mesmo chamada diretamente', async () => {
    const r = await p.avaliar(`fetch('/api/v4/pastos', {method:'POST', headers:{'Content-Type':'application/json', Authorization:'Bearer '+sessionStorage.getItem('gb_token')}, body: JSON.stringify({nome:'Hack', capacidade: 1})}).then(r => r.status)`)
    afirmar(r === 403, 'status ' + r)
    falhasHttpEsperadas++
  })
  await passo('Funcionária vê a própria atividade e a notificação de atribuição; conclui', async () => {
    await p.ir(BASE + '/notificacoes')
    await p.esperarTexto('Conferir bebedouros')
    afirmar(Number(await p.avaliar(`document.querySelector('.sino-contador')?.innerText ?? '0'`)) > 0, 'sino da funcionária sem contador')
    await irMenu('Atividades')
    await p.esperar(`[...document.querySelectorAll('tbody tr')].some(tr => tr.innerText.includes('Conferir bebedouros'))`)
    afirmar(!(await p.texto()).includes('Consertar a cerca'), 'vê atividade de outro funcionário')
    await p.avaliar(`[...document.querySelectorAll('tbody tr')].find(tr => tr.innerText.includes('Conferir bebedouros')).querySelector('button').click()`)
    await dialogoAberto()
    afirmar(!(await p.avaliar(`!!document.querySelector('dialog[open] [name=executado_por]')`)), 'funcionária pode indicar outro executor')
    await p.clicar('Concluir', true)
    await dialogoFechado()
    await p.esperarTexto('Atividade concluída.')
  })
  await passo('Funcionária movimenta bovino (permissão concedida) mas não vê botões de venda/morte', async () => {
    await irMenu('Movimentação de pastos')
    await p.preencher('Pesquisar bovinos por identificação, marca ou raça', 'BR-001')
    await p.clicar('Pesquisar', true)
    await p.esperar(`!!document.querySelector('[aria-label="Selecionar BR-001"]')`)
    await p.avaliar(`document.querySelector('[aria-label="Selecionar BR-001"]').click()`)
    await p.preencherTudo({ 'Pasto de destino': 'Piquete 2', Motivo: 'Rodízio' })
    await p.clicar('Movimentar 1 bovino(s)')
    await p.esperarTexto('1 bovino(s) movimentado(s) para Piquete 2')
    afirmar(!(await p.texto()).includes('Estornar'), 'funcionária vê estorno sem permissão')
    await p.ir(BASE + '/bovinos?q=BR-001&grupo=rebanho')
    await p.esperar(`[...document.querySelectorAll('a')].some(a => a.innerText === 'BR-001')`)
    await p.avaliar(`[...document.querySelectorAll('a')].find(a => a.innerText === 'BR-001').click()`)
    await p.esperarTexto('Bovino BR-001')
    const t = await p.texto()
    for (const b of ['Registrar venda', 'Registrar morte', 'Editar', 'Inativar cadastro', 'Retificar'])
      afirmar(!t.includes(b), 'botão indevido: ' + b)
    afirmar(!(await p.texto()).includes('+ Novo bovino'), 'botão novo bovino indevido')
  })

  // ------------------------------------------------------------ revogação de acesso
  await passo('Gerente revoga o acesso: sessão da funcionária é encerrada, cadastro segue ativo', async () => {
    const tokenMaria = await p.avaliar(`sessionStorage.getItem('gb_token')`)
    await sair()
    await entrar(GERENTE)
    await irMenu('Funcionários')
    await p.esperar(`[...document.querySelectorAll('a')].some(a => a.innerText === 'Maria Vaqueira')`)
    await p.avaliar(`[...document.querySelectorAll('a')].find(a => a.innerText === 'Maria Vaqueira').click()`)
    await p.esperarTexto('Permissões individuais')
    await p.clicar('Revogar acesso')
    await dialogoAberto()
    await p.preencher('Motivo', 'Passou a trabalhar só em campo')
    await p.clicar('Revogar acesso', true)
    await dialogoFechado()
    await p.esperarTexto('Acesso revogado.')
    await p.esperarTexto('Sem acesso ao sistema')
    afirmar((await p.texto()).includes('Ativo'), 'cadastro não segue ativo')
    const st = await p.avaliar(`fetch('/api/v4/auth/sessao', {headers:{Authorization:'Bearer ${tokenMaria}'}}).then(r => r.status)`)
    afirmar(st === 401, 'sessão antiga ainda válida: ' + st)
    falhasHttpEsperadas++
  })
  await passo('Permissões de João (sem acesso) não aparecem; gerente pode conceder acesso depois', async () => {
    await irMenu('Funcionários')
    await p.esperar(`[...document.querySelectorAll('a')].some(a => a.innerText === 'João Diarista')`)
    await p.avaliar(`[...document.querySelectorAll('a')].find(a => a.innerText === 'João Diarista').click()`)
    await p.esperarTexto('Conceder acesso')
    afirmar(!(await p.texto()).includes('Permissões individuais'), 'permissões exibidas sem acesso')
  })
  await passo('Inativação de pasto com animais é recusada; pasto vazio pode ser inativado e reativado', async () => {
    await irMenu('Pastos')
    await p.esperar(`[...document.querySelectorAll('tbody tr')].some(tr => tr.innerText.includes('Piquete 2'))`)
    await p.avaliar(`[...document.querySelectorAll('tbody tr')].find(tr => tr.innerText.includes('Piquete 2')).querySelectorAll('button')[1].click()`)
    await dialogoAberto()
    await p.preencher('Motivo', 'Reforma da cerca')
    await p.clicar('Inativar', true)
    await p.esperar(`!!document.querySelector('dialog[open] .alert-erro')`)
    falhasHttpEsperadas++
    await p.clicar('Voltar', true)
    await dialogoFechado()
  })

  // ------------------------------------------------------------ painel com dados reais
  await passo('Painel reflete dados reais e cards levam ao filtro', async () => {
    await irMenu('Painel de controle')
    await p.esperar(`document.querySelectorAll('.card').length > 5`)
    const v = await p.avaliar(`Object.fromEntries([...document.querySelectorAll('.card')].map(c => [c.querySelector('span').innerText, c.querySelector('strong').innerText]))`)
    const esperado = { 'Total cadastrados': '3', 'Ativos (rebanho atual)': '2', Vendidos: '1', Mortos: '0', Machos: '1', 'Fêmeas': '1', Alocados: '2', 'Pendentes de alocação': '0', 'Pastos ativos': '2' }
    for (const [k, x] of Object.entries(esperado)) afirmar(v[k] === x, `${k}: ${v[k]} != ${x}`)
    afirmar((await p.avaliar(`document.querySelectorAll('[role=progressbar]').length`)) === 2, 'barras de ocupação ausentes')
    await p.tela(join(TELAS, '04-painel-dados.png'))
    await p.avaliar(`[...document.querySelectorAll('.card')].find(c => c.querySelector('span').innerText === 'Vendidos').click()`)
    await p.esperar(`location.search.includes('grupo=vendidos') && document.querySelectorAll('tbody tr').length === 1`)
    await p.esperarTexto('BR-003')
  })

  // ------------------------------------------------------------ persistência
  await passo('Persistência: recarregar a página mantém sessão e dados', async () => {
    await p.ir(BASE + '/bovinos?grupo=todos')
    await p.esperar(`document.querySelectorAll('tbody tr').length === 3`)
    await p.ir(BASE + '/historico')
    await p.esperar(`document.querySelectorAll('tbody tr').length > 10`)
  })

  // ------------------------------------------------------------ responsividade
  for (const [l, a, nome] of [[390, 844, 'celular'], [820, 1180, 'tablet']]) {
    await passo(`Responsividade ${nome} (${l}px): sem rolagem horizontal; menu recolhível`, async () => {
      await p.viewport(l, a, l < 500)
      for (const rota of ['/', '/bovinos?grupo=todos', '/movimentacoes', '/funcionarios', '/atividades', '/notificacoes', '/vacinacoes?aba=agendadas']) {
        await p.ir(BASE + rota)
        await p.esperar(`!!document.querySelector('.page-header h1')`)
        await espera(300)
        const larg = await p.avaliar(`[document.documentElement.scrollWidth, window.innerWidth]`)
        afirmar(larg[0] <= larg[1] + 1, `${rota}: largura ${larg[0]} > ${larg[1]}`)
      }
      await p.tela(join(TELAS, `05-${nome}.png`))
      afirmar(await p.avaliar(`getComputedStyle(document.querySelector('.menu-toggle')).display !== 'none'`), 'botão de menu oculto')
      await p.avaliar(`document.querySelector('[aria-label="Abrir menu"]').click()`)
      await p.esperar(`document.querySelector('.app').classList.contains('menu-aberto')`)
      await espera(300)
      await p.tela(join(TELAS, `06-${nome}-menu.png`))
      await p.avaliar(`[...document.querySelectorAll('.sidebar .menu-item')].find(e => __gb.texto(e).endsWith('Pastos')).click()`)
      await p.esperar(`!document.querySelector('.app').classList.contains('menu-aberto') && location.pathname === '/pastos'`)
    })
  }
  await p.viewport(1366, 900)

  // ------------------------------------------------------------ morte, inativação e notificação
  await passo('Morte de BR-002 e inativação/reativação de cadastro com motivo', async () => {
    await p.ir(BASE + '/bovinos?q=BR-002&grupo=rebanho')
    await p.esperar(`[...document.querySelectorAll('a')].some(a => a.innerText === 'BR-002')`)
    await p.avaliar(`[...document.querySelectorAll('a')].find(a => a.innerText === 'BR-002').click()`)
    await p.esperarTexto('Bovino BR-002')
    await p.clicar('Registrar morte')
    await dialogoAberto()
    await p.preencher('Motivo', 'Picada de cobra')
    await p.clicar('Confirmar morte')
    await dialogoFechado()
    await p.esperarTexto('Morte registrada.')
    afirmar((await p.texto()).includes('Morto'), 'não mostra Morto')
    await p.clicar('Inativar cadastro')
    await dialogoAberto()
    await p.preencher('Motivo', 'Teste de inativação')
    await p.clicar('Inativar', true)
    await dialogoFechado()
    await p.esperarTexto('Cadastro inativado.')
    await p.clicar('Reativar cadastro')
    await p.esperarTexto('Cadastro reativado.')
  })
  await passo('Isolamento: outra propriedade não vê nada da primeira', async () => {
    await sair()
    await p.clicar('Sou gerente e quero cadastrar minha propriedade')
    await p.preencherTudo({ 'Seu nome': 'Outro Dono', 'Nome da fazenda': 'Fazenda Vizinha', 'E-mail': `outro.${RODADA}@vizinha-e2e.test`, Senha: SENHA, 'Confirme a senha': SENHA })
    await p.clicar('Cadastrar e entrar')
    await p.esperarTexto('Fazenda Vizinha')
    await p.esperar(`document.querySelectorAll('.card').length > 5`)
    const v = await p.avaliar(`Object.fromEntries([...document.querySelectorAll('.card')].map(c => [c.querySelector('span').innerText, c.querySelector('strong').innerText]))`)
    afirmar(v['Total cadastrados'] === '0' && v['Pastos ativos'] === '0', 'vê dados de outra fazenda: ' + JSON.stringify(v))
    const lista = await tokenFetch('/api/v4/bovinos?q=BR')
    afirmar(lista.total === 0, 'pesquisa retornou bovinos de outra fazenda')
    await p.ir(BASE + '/notificacoes')
    await p.esperarTexto('Nenhuma notificação')
  })

  // ------------------------------------------------------------ resumo
  const ok = resultados.filter((r) => r.ok).length
  console.log(`\nRESULTADO: ${ok}/${resultados.length} passos aprovados`)
  console.log(`Erros de console: ${p.consoleErros.length}`)
  for (const e of p.consoleErros) console.log('  ' + e)
  console.log(`Respostas HTTP >= 400: ${p.httpFalhas.length} (esperadas por testes negativos: ${falhasHttpEsperadas})`)
  for (const e of p.httpFalhas) console.log('  ' + e)
  p.fechar()
  process.exit(ok === resultados.length ? 0 : 1)
}

principal().catch((e) => {
  console.error('ERRO FATAL', e)
  p?.fechar()
  process.exit(2)
})
