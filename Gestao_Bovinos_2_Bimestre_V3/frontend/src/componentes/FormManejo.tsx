// Formulário de registro de manejo de um bovino (usado na ficha e na tela de Manejo).
import { useState } from 'react'
import { api } from '../api/cliente'
import type { Lista, Medicamento } from '../api/tipos'
import { CATEGORIAS_MANEJO, comNumeros, dadosDoFormulario, hoje, UNIDADES_DOSE } from '../util/formato'
import { Campo, Formulario, useAcao, useDados } from './ui'

const COM_PRODUTO = new Set(['Medicamento', 'Vermífugo'])

export function FormManejo({ bovinoId, aoSalvar }: { bovinoId: string; aoSalvar: () => void }) {
  const acao = useAcao()
  const [categoria, setCategoria] = useState('')
  const [chave, setChave] = useState(0)
  const meds = useDados(() => api.get<Lista<Medicamento>>('/medicamentos?ativo=true').then((r) => r.itens), [])
  const produto = COM_PRODUTO.has(categoria)

  return (
    <Formulario
      key={chave}
      ocupado={acao.ocupado}
      erro={acao.erro}
      sucesso={acao.sucesso}
      botao="Registrar manejo"
      aoEnviar={async (form) => {
        const d = comNumeros(dadosDoFormulario(form), ['dose'])
        const r = await acao.executar(
          () => api.post('/manejos', { ...d, bovino_id: bovinoId }),
          'Manejo registrado.',
        )
        if (r) {
          setCategoria('')
          setChave((c) => c + 1)
          aoSalvar()
        }
      }}
    >
      <Campo
        nome="categoria"
        rotulo="Categoria"
        obrigatorio
        opcoes={CATEGORIAS_MANEJO}
        aoMudar={setCategoria}
        ajuda="Lactação, reprodução, medicamentos, vermifugação e outros cuidados."
      />
      <Campo nome="data_manejo" rotulo="Data" tipo="date" obrigatorio max={hoje()} valor={hoje()} />
      <Campo nome="descricao" rotulo="Descrição do procedimento" obrigatorio multilinha largo maxLength={500} />
      {produto && (
        <>
          <Campo
            nome="medicamento_id"
            rotulo="Medicamento / vermífugo"
            opcoes={(meds.dados ?? []).map((m) => ({ valor: m.id, rotulo: m.nome }))}
            vazio={meds.carregando ? 'Carregando…' : meds.dados?.length ? 'Selecione (opcional)' : 'Nenhum medicamento ativo cadastrado'}
          />
          <Campo nome="dose" rotulo="Dose" tipo="number" min="0" passo="0.001" />
          <Campo nome="unidade_dose" rotulo="Unidade" opcoes={UNIDADES_DOSE} />
          <Campo nome="via_aplicacao" rotulo="Via de aplicação" maxLength={60} placeholder="Ex.: subcutânea" />
        </>
      )}
    </Formulario>
  )
}
