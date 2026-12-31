# 6. Medir a chance de virar lei com riscos concorrentes

**Data:** 31/12/2026 · **Situação:** aceita

## Contexto

Dos projetos de 2019 a 2026, quase metade ainda está aberta. Dividir "viraram lei" por "apresentados" mistura projeto de sete anos com projeto de sete meses. Usar Kaplan-Meier só com o evento "virou lei" também erra: trata o arquivado como se ainda pudesse virar lei.

## Decisão

Usar a incidência acumulada (estimador de Aalen-Johansen). Projeto arquivado, retirado ou apensado sai do grupo em risco e entra na conta como outro fim.

## Consequências

- A chance em seis anos é de 2,3% para projeto de deputado e 42% para projeto do Executivo.
- Projeto apensado conta como outro fim, embora o texto principal ao qual ele foi juntado possa virar lei. A taxa vale para o projeto como apresentado.
- Situação não informada (7% da base) fica fora desse cálculo.
