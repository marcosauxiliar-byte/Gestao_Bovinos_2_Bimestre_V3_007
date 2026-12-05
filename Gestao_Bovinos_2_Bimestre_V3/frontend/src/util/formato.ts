// Formatação e rótulos em português (datas no fuso de Brasília).

const FUSO = 'America/Sao_Paulo'

/** Data de hoje (AAAA-MM-DD) no fuso de Brasília — usada nos limites dos campos de data. */
export function hoje(): string {
  return new Intl.DateTimeFormat('sv-SE', { timeZone: FUSO, year: 'numeric', month: '2-digit', day: '2-digit' }).format(
    new Date(),
  )
}

/** 'AAAA-MM-DD' -> 'DD/MM/AAAA'. */
export function data(valor: string | null | undefined): string {
  if (!valor) return '—'
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(valor)
  return m ? `${m[3]}/${m[2]}/${m[1]}` : valor
}

/** Instante UTC ISO -> 'DD/MM/AAAA HH:MM' no horário de Brasília. */
export function dataHora(valor: string | null | undefined): string {
  if (!valor) return '—'
  const d = new Date(valor)
  if (Number.isNaN(d.getTime())) return valor
  return new Intl.DateTimeFormat('pt-BR', {
    timeZone: FUSO,
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(d)
}

export function numero(valor: number | null | undefined, casas = 0): string {
  if (valor === null || valor === undefined) return '—'
  return valor.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: Math.max(casas, 2) })
}

export function peso(valor: number | null | undefined): string {
  return valor === null || valor === undefined ? '—' : `${numero(valor)} kg`
}

export function idade(nascimento: string | null | undefined): string {
  if (!nascimento) return '—'
  const [a, m, d] = nascimento.split('-').map(Number)
  const [ha, hm, hd] = hoje().split('-').map(Number)
  let meses = (ha - a) * 12 + (hm - m)
  if (hd < d) meses -= 1
  if (meses < 0) return '—'
  if (meses < 12) return `${meses} ${meses === 1 ? 'mês' : 'meses'}`
  const anos = Math.floor(meses / 12)
  const resto = meses % 12
  return `${anos} ${anos === 1 ? 'ano' : 'anos'}${resto ? ` e ${resto} ${resto === 1 ? 'mês' : 'meses'}` : ''}`
}

export const ROTULO_CONDICAO: Record<string, string> = { VIVO: 'Vivo', VENDIDO: 'Vendido', MORTO: 'Morto' }
export const ROTULO_ALOCACAO: Record<string, string> = {
  ALOCADO: 'Alocado',
  PENDENTE: 'Pendente de alocação',
  NAO_SE_APLICA: 'Não se aplica',
}
export const ROTULO_MOVIMENTACAO: Record<string, string> = {
  ALOCACAO: 'Alocação',
  TRANSFERENCIA: 'Transferência',
  SAIDA: 'Saída',
  ESTORNO: 'Estorno',
  MIGRACAO: 'Posição migrada da V3',
}
export const ROTULO_VACINACAO: Record<string, string> = {
  PENDENTE: 'Agendada',
  APLICADA: 'Aplicada',
  CANCELADA: 'Cancelada',
  ANULADA: 'Anulada',
}
export const ROTULO_ATIVIDADE: Record<string, string> = {
  PENDENTE: 'Pendente',
  CONCLUIDA: 'Concluída',
  CANCELADA: 'Cancelada',
}
export const ROTULO_PRIORIDADE: Record<string, string> = { ALTA: 'Alta', MEDIA: 'Média', INFORMATIVA: 'Informativa' }
export const ROTULO_ACESSO: Record<string, string> = {
  ATIVO: 'Com acesso',
  CONVITE_PENDENTE: 'Convite pendente',
  CONVITE_EXPIRADO: 'Convite expirado',
  SEM_CONVITE: 'Acesso sem convite válido',
  SEM_ACESSO: 'Sem acesso ao sistema',
}
export const ROTULO_EVENTO: Record<string, string> = {
  CADASTRO: 'Cadastro',
  PRIMEIRA_ALOCACAO: 'Primeira alocação',
  ALOCACAO: 'Alocação',
  TRANSFERENCIA: 'Transferência',
  SAIDA: 'Saída do pasto',
  ESTORNO: 'Estorno',
  VENDA: 'Venda',
  MORTE: 'Morte',
  VACINA_AGENDADA: 'Vacina agendada',
  VACINA_APLICADA: 'Vacina aplicada',
  MANEJO: 'Manejo',
}

export function rotuloEvento(tipo: string): string {
  if (ROTULO_EVENTO[tipo]) return ROTULO_EVENTO[tipo]
  const t = tipo.replace(/_/g, ' ').toLowerCase()
  return t.charAt(0).toUpperCase() + t.slice(1)
}

export const SEXOS = ['Fêmea', 'Macho']
export const TIPOS_PASTO = ['Próprio', 'Alugado']
export const CATEGORIAS_MANEJO = ['Cuidados diários', 'Lactação', 'Reprodução', 'Medicamento', 'Vermífugo', 'Outro']
export const UNIDADES_DOSE = ['mL', 'mg', 'g', 'UI', 'dose', 'comprimido', 'outro']
export const TIPOS_VINCULO = ['CLT', 'Diarista', 'Temporário', 'Terceirizado', 'Familiar', 'Proprietário', 'Outro']

/** Converte os valores de um formulário em objeto, removendo campos vazios. */
export function dadosDoFormulario(form: HTMLFormElement): Record<string, string> {
  const saida: Record<string, string> = {}
  new FormData(form).forEach((valor, chave) => {
    const texto = String(valor).trim()
    if (texto !== '') saida[chave] = texto
  })
  return saida
}

/** Converte campos numéricos (aceita vírgula decimal). */
export function comNumeros(dados: Record<string, string>, campos: string[]): Record<string, string | number> {
  const saida: Record<string, string | number> = { ...dados }
  for (const c of campos) {
    if (dados[c] !== undefined) {
      const n = Number(dados[c].replace(',', '.'))
      saida[c] = Number.isFinite(n) ? n : dados[c]
    }
  }
  return saida
}
