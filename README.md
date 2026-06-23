# Simulador MIC-1

Simulador da arquitetura MIC-1 (Tanenbaum), desenvolvido como trabalho final
da disciplina de Arquiteturas de Computadores — turma A1, semestre 26.1.

O MIC-1 é uma arquitetura didática que ilustra a relação entre microarquitetura
e ISA: cada instrução de máquina é executada através de uma sequência de
microinstruções (passos de busca, decodificação e execução), em vez de ser
implementada diretamente em hardware.

## Funcionalidades

- Simulação completa do ciclo de busca-decodificação-execução via microprograma,
  implementando fielmente as 79 linhas de microcódigo do MIC-1 (registrador
  `MPC` controlando estados de 0 a 78)
- **Suporte completo à ISA do MIC-1** — todas as 16 instruções implementadas
  (ver tabela abaixo)
- ULA dedicada (`ADD`, `AND`, inversão, shift à esquerda), usada por todo o
  microprograma para refletir o datapath real do MIC-1
- **Cache L1** de mapeamento direto (16 linhas, política write-through),
  posicionada entre a CPU e a memória principal, com contagem de hits/misses
- Montador (assembler) embutido: converte código-fonte em instruções de 16 bits
- Suporte a **labels** (rótulos) para saltos, ex: `LOOP:`, `FIM:`
- Suporte a comentários no código-fonte usando `/`
- Suporte a valores literais diretos em memória (dados/variáveis no programa)
- Interface gráfica (Tkinter) com:
  - Visualização do código carregado
  - Painel de estado da CPU (MPC, PC, AC, SP, MAR, MBR, IR, TIR, A, flags Z/N)
  - Estatísticas de cache (hits/misses) em tempo real
  - Execução passo a passo, contínua, pausa e reset

### Instruções suportadas (ISA completa do MIC-1)

| Mnemônico | Opcode (bin) | Descrição                                          | Suporte |
|-----------|--------------|------------------------------------------------------|:-------:|
| `LODD`    | 0000         | Carrega valor da memória no AC                        | ✅ |
| `STOD`    | 0001         | Armazena o AC na memória                               | ✅ |
| `ADDD`    | 0010         | Soma valor da memória ao AC                            | ✅ |
| `SUBD`    | 0011         | Subtrai valor da memória do AC                         | ✅ |
| `JPOS`    | 0100         | Salta se AC > 0                                        | ✅ |
| `JZER`    | 0101         | Salta se AC == 0                                       | ✅ |
| `JUMP`    | 0110         | Salto incondicional                                    | ✅ |
| `LOCO`    | 0111         | Carrega constante no AC                                | ✅ |
| `LODL`    | 1000         | Carrega valor relativo ao SP no AC (variável local)    | ✅ |
| `STOL`    | 1001         | Armazena o AC em endereço relativo ao SP               | ✅ |
| `ADDL`    | 1010         | Soma valor relativo ao SP ao AC                        | ✅ |
| `SUBL`    | 1011         | Subtrai valor relativo ao SP do AC                     | ✅ |
| `JNEG`    | 1100         | Salta se AC < 0                                        | ✅ |
| `JNZE`    | 1101         | Salta se AC != 0                                       | ✅ |
| `CALL`    | 1110         | Chama sub-rotina (empilha PC de retorno)               | ✅ |
| `PSHI`    | 1111 0000    | Push indireto (empilha valor apontado pelo AC)         | ✅ |
| `POPI`    | 1111 0010    | Pop indireto (desempilha para endereço apontado pelo AC)| ✅ |
| `PUSH`    | 1111 0100    | Empilha o AC na pilha                                  | ✅ |
| `POP`     | 1111 0110    | Desempilha o topo da pilha para o AC                   | ✅ |
| `RETN`    | 1111 1000    | Retorna de sub-rotina (desempilha PC)                  | ✅ |
| `SWAP`    | 1111 1010    | Troca os valores de AC e SP                            | ✅ |
| `INSP`    | 1111 1100    | Incrementa SP (Increment Stack Pointer)                | ✅ |
| `DESP`    | 1111 1110    | Decrementa SP (Decrement Stack Pointer)                | ✅ |
| `HALT`    | —            | Encerra a execução (implementada como instrução especial `0xFFFF` no montador) | ✅ |

Instruções `0000`–`1101` usam 12 bits de endereço/operando. A partir de
`1110` (`CALL`) e `1111-xxxx` (instruções de pilha), os 4 bits seguintes do
opcode também são usados para diferenciar a instrução, restando 8 bits de
operando para `INSP`/`DESP` (campo `smask`).

## Cache

O simulador inclui uma cache L1 simples para fins didáticos:

- **Mapeamento direto**, 16 linhas, 1 palavra por linha (sem blocos maiores)
- **Write-through**: toda escrita vai para a cache e para a RAM simultaneamente
- Estatísticas de **hits** e **misses** exibidas em tempo real na interface
- Resetada automaticamente a cada novo carregamento de programa

## Requisitos

- Python 3.x
- Tkinter (geralmente incluso na instalação padrão do Python; em algumas
  distros Linux pode ser necessário instalar separadamente, ex:
  `sudo apt install python3-tk`)

## Como executar

1. Clone o repositório ou baixe os arquivos
2. Execute o simulador:
   ```bash
   python "SIMULADOR_MIC-1_FINAL.py"
   ```
3. Clique em **"📂 Carregar Arquivo"**
4. Selecione um arquivo `.txt` com o programa em assembly MIC-1 (ex: `teste1.txt`)
5. Use os controles na parte inferior:
   - **⏹ Reset** — recarrega o programa do zero
   - **⏭ Passo** — executa uma instrução por vez
   - **▶ Executar** — roda continuamente
   - **⏸ Pausar** — interrompe a execução contínua

## Formato do arquivo de entrada

Programas são escritos em assembly MIC-1, um comando por linha. Rótulos
(labels) são definidos com `nome:` no início da linha e podem ser usados
como destino de saltos. Comentários começam com `/`.

Exemplo (`teste1.txt`):

```asm
INICIO: LOCO 1
        STOD 50      / Mem[50] = 1
        LOCO 4       

LOOP:   JZER FIM     / Ao invés de usar números, use a tag FIM
        SUBD 50
        JUMP LOOP    / Pula de volta para a tag LOOP

FIM:    HALT
```

## Estrutura do projeto

```
simuladorMIC1/
├── SIMULADOR_MIC-1_FINAL.py   # simulador + interface gráfica
├── teste1.txt                  # programa de exemplo
└── README.md
```

## Autores

- João Pedro Saliveros Cordeiro
- Rafael Ribeiro Ramos Pinto
