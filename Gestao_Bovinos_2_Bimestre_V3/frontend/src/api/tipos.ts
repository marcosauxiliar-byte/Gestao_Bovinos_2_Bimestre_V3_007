// Tipos das respostas da API V4.

export interface Lista<T> {
  itens: T[]
  total: number
}

export interface Pagina<T> extends Lista<T> {
  pagina: number
  por_pagina: number
}

export type Condicao = 'VIVO' | 'VENDIDO' | 'MORTO'
export type SituacaoAlocacao = 'ALOCADO' | 'PENDENTE' | 'NAO_SE_APLICA'

export interface Sessao {
  usuario: { id: string; nome: string; email: string; perfil: 'gerente' | 'funcionario'; funcionario_id: string | null }
  fazenda: { id: string; nome: string; ativo: boolean }
  permissoes: string[]
}

export interface Bovino {
  id: string
  identificacao: string
  marca: string | null
  sexo: 'Fêmea' | 'Macho' | null
  raca: string | null
  data_nascimento: string | null
  peso_kg: number | null
  pasto_id: string | null
  pasto_nome: string | null
  condicao: Condicao
  situacao_alocacao: SituacaoAlocacao
  data_baixa: string | null
  motivo_baixa: string | null
  ativo: boolean
  inativado_em: string | null
  motivo_inativacao: string | null
  fonte: string
  criado_em: string
  retificacoes?: Retificacao[]
}

export interface Retificacao {
  id: string
  campo: string
  valor_anterior: string
  valor_novo: string
  motivo: string
  criado_em: string
}

export interface Pasto {
  id: string
  nome: string
  tipo: 'Próprio' | 'Alugado' | null
  capacidade: number
  area_ha: number | null
  observacoes: string | null
  ativo: boolean
  motivo_inativacao: string | null
  ocupacao: number
  vagas: number
  taxa_ocupacao: number
}

export interface Movimentacao {
  id: string
  bovino_id: string
  bovino_identificacao: string
  tipo: 'ALOCACAO' | 'TRANSFERENCIA' | 'SAIDA' | 'ESTORNO' | 'MIGRACAO'
  pasto_origem_nome: string | null
  pasto_destino_nome: string | null
  lote_id: string | null
  motivo: string | null
  movimentacao_estornada_id: string | null
  data_movimentacao: string | null
  ocorrido_em: string
  responsavel_email: string | null
}

export interface TipoVacina {
  id: string
  nome: string
  sexo_indicado: 'Fêmea' | 'Macho' | 'Ambos' | null
  idade_indicada: string | null
  idade_minima_meses: number | null
  idade_maxima_meses: number | null
  intervalo_reforco_dias: number | null
  intervalo_minimo_dias: number | null
  dose_unica: boolean
  observacoes: string | null
  ativo: boolean
  motivo_inativacao: string | null
}

export interface Vacinacao {
  id: string
  bovino_id: string
  bovino_identificacao: string
  tipo_vacina_id: string
  vacina_nome: string
  status: 'PENDENTE' | 'APLICADA' | 'CANCELADA' | 'ANULADA'
  numero_dose: number | null
  data_prevista: string | null
  data_aplicacao: string | null
  dose: string | null
  lote_produto: string | null
  observacoes: string | null
  motivo_cancelamento: string | null
  proxima_dose_em: string | null
}

export interface Medicamento {
  id: string
  nome: string
  principio_ativo: string | null
  apresentacao: string | null
  unidade_dose: string | null
  carencia_carne_dias: number | null
  carencia_leite_dias: number | null
  observacoes: string | null
  ativo: boolean
  motivo_inativacao: string | null
}

export interface Manejo {
  id: string
  bovino_id: string
  bovino_identificacao: string
  categoria: string
  descricao: string
  data_manejo: string
  medicamento_id: string | null
  medicamento_nome: string | null
  dose: number | null
  unidade_dose: string | null
  via_aplicacao: string | null
  status: 'REGISTRADO' | 'ANULADO'
  motivo_anulacao: string | null
  responsavel_email: string | null
}

export interface Atividade {
  id: string
  descricao: string
  responsavel_id: string | null
  responsavel_nome: string | null
  responsavel_usuario_id: string | null
  prazo: string | null
  bovino_identificacao: string | null
  pasto_nome: string | null
  status: 'PENDENTE' | 'CONCLUIDA' | 'CANCELADA'
  executado_por: string | null
  executado_por_nome: string | null
  data_execucao: string | null
  observacao_execucao: string | null
  concluida_em: string | null
  concluida_por_nome: string | null
  motivo_cancelamento: string | null
  criado_em: string
  criado_por_nome: string | null
}

export interface Funcionario {
  id: string
  nome: string
  funcao: string
  tipo_vinculo: string
  telefone?: string | null
  cpf?: string | null
  email?: string | null
  data_inicio?: string
  data_encerramento?: string | null
  observacoes?: string | null
  acesso_sistema: boolean
  usuario_id?: string | null
  ativo: boolean
  motivo_inativacao?: string | null
  perfil?: string | null
  gerente?: boolean
  ultimo_login_em?: string | null
  situacao_acesso?: 'ATIVO' | 'CONVITE_PENDENTE' | 'CONVITE_EXPIRADO' | 'SEM_CONVITE' | 'SEM_ACESSO'
  permissoes?: PermissoesFuncionario
  convite?: ResultadoConvite
}

export interface ResultadoConvite {
  id: string
  email: string
  expira_em: string
  envio: 'EMAIL' | 'MANUAL' | 'FALHOU'
  codigo?: string
  mensagem: string
}

export interface PermissaoCatalogo {
  codigo: string
  modulo: string
  descricao: string
  delegavel: boolean
  padrao: boolean
}

export interface PermissoesFuncionario {
  perfil: string
  padrao_do_perfil: string[]
  especificas: Record<string, boolean>
  efetivas: string[]
}

export interface Convite {
  id: string
  email: string
  funcionario_nome: string | null
  criado_em: string
  expira_em: string
  situacao: 'PENDENTE' | 'USADO' | 'CANCELADO' | 'EXPIRADO'
}

export interface EventoHistorico {
  id: string
  bovino_id: string | null
  bovino_identificacao: string | null
  tipo_evento: string
  descricao: string
  responsavel_email: string | null
  ocorrido_em: string
}

export type Prioridade = 'ALTA' | 'MEDIA' | 'INFORMATIVA'

export interface Notificacao {
  id: string
  tipo: string
  natureza: 'PENDENCIA' | 'EVENTO'
  prioridade: Prioridade
  titulo: string
  mensagem: string
  link: string
  criada_em: string
  atualizada_em: string
  resolvida_em: string | null
  lida: boolean
  resolvida: boolean
}

export interface ContadorNotificacoes {
  nao_lidas: number
  por_prioridade: Record<Prioridade, number>
}

export interface PastoIndicador {
  id: string
  nome: string
  capacidade: number
  ocupacao: number
  vagas: number
  taxa_ocupacao: number
}

export interface Indicadores {
  data_referencia: string
  definicoes: Record<string, string>
  rebanho?: {
    total_cadastrados: number
    ativos: number
    inativos: number
    vendidos: number
    mortos: number
    machos: number
    femeas: number
    alocados: number
    pendentes_alocacao: number
    peso_medio_kg: number | null
  }
  pastos?: {
    total: number
    disponiveis: number
    lotados: number
    capacidade_total: number
    ocupacao_total: number
    taxa_ocupacao: number
    lista: PastoIndicador[]
  }
  vacinacao?: {
    pendentes: number
    atrasadas: number
    proximos_7_dias: number
    aplicadas: number
    aplicadas_ultimos_30_dias: number
    reforcos_vencidos: number
    reforcos_proximos_30_dias: number
    reforcos_a_vencer: {
      bovino_id: string
      bovino_identificacao: string
      tipo_vacina_id: string
      vacina_nome: string
      ultima_aplicacao: string
      proxima_dose_em: string
    }[]
  }
  atividades?: { pendentes: number; atrasadas: number; vencendo_3_dias: number; escopo: 'todas' | 'proprias' }
  equipe?: { funcionarios_ativos: number; com_acesso: number; sem_acesso: number }
  atividades_recentes?: EventoHistorico[]
}
