# Painel de Gestão de Pessoas em Power BI

Um painel de RH feito para a diretoria olhar uma tela só e saber três coisas: quais áreas estão perdendo gente acima da meta, onde a hora extra passou do orçamento e como andam as faltas. Dá para filtrar por ano e por cidade.

Os dados são fictícios. Criei a base só para este projeto, então nenhum nome ou número é de uma empresa real.

![Painel de Gestão de Pessoas](imagens/painel.png)

## O que tem no painel

No topo ficam quatro cartões: quantas áreas estão fora da meta de turnover, quantas estouraram o orçamento de hora extra, o turnover da empresa e a média de faltas por pessoa. Os dois últimos vêm comparados com o mesmo período do ano anterior.

Logo abaixo, um placar mostra cada área numa linha, com pessoas, turnover contra a meta, hora extra contra o orçamento, horas extras e faltas por pessoa, nota média de desempenho e uma situação final (na meta, atenção ou fora da meta). No fim da página, um mapa de calor mostra mês a mês quanto do orçamento de hora extra cada área usou.

## Como montei

A base tem uma tabela `Folha`, com uma linha por pessoa por mês, e as tabelas `Funcionarios`, `Areas` e `Calendario`. Também criei uma tabela `Dicionario` explicando os campos e deixei todas as medidas numa tabela `Medidas`, cada uma com descrição preenchida no próprio Power BI.

O turnover é calculado sobre a média de pessoas ativas no fim de cada mês, e não sobre o quadro do último dia. Como 2026 só tem dados até setembro, o número é anualizado para dar para comparar com a meta, que é anual.

Quando o filtro pega mais de uma área, a meta da empresa não é uma média simples. Cada área pesa pelo número de pessoas que tem, senão uma área com 30 pessoas puxaria a meta tanto quanto uma com 130.

O orçamento de hora extra também acompanha o filtro de cidade: se você escolhe uma cidade, cada área fica só com a parte do orçamento proporcional às pessoas dela naquela cidade. O custo da hora extra segue a conta da CLT, com hora normal igual a salário dividido por 220 e adicional de 50%.

Os cartões, o placar, o mapa de calor e o cabeçalho não são visuais nativos. São medidas DAX que montam HTML, CSS e SVG, exibidas com o visual HTML Content. Uma medida chamada `HTML CSS Base` guarda as cores e os componentes que as outras reaproveitam, então mudar o estilo num lugar muda o painel inteiro.

Para os filtros nativos combinarem com o resto, escrevi um script em Python (`gerar_tema_gestao_pessoas.py`) que gera o tema do Power BI com a mesma paleta dos visuais em HTML.

## Algumas medidas

### Turnover

Primeiro a média de ativos, depois os desligamentos, o turnover do período e, por fim, a versão anualizada e a do ano anterior.

```dax
Média de Ativos =
DIVIDE (
    SUMX ( VALUES ( Calendario[Início do Mês] ), [Ativos no Mês] ),
    [Meses no Período]
)

Desligamentos =
VAR Saidas = CALCULATE ( COUNTROWS ( Folha ), Folha[Desligamento no Mês] = "Sim" )
RETURN
    IF ( NOT ISEMPTY ( Folha ), Saidas + 0 )

Turnover no Período = DIVIDE ( [Desligamentos], [Média de Ativos] )

Turnover Anualizado = DIVIDE ( [Turnover no Período] * 12, [Meses no Período] )

Turnover Anualizado Ano Anterior =
CALCULATE ( [Turnover Anualizado], SAMEPERIODLASTYEAR ( Calendario[Data] ) )
```

O `+ 0` em Desligamentos é para o cartão mostrar zero quando ninguém saiu, em vez de ficar em branco. O `IF` antes dele evita que apareça zero para áreas que nem existem no período filtrado.

### Meta ponderada

```dax
Meta de Turnover =
IF (
    HASONEVALUE ( Areas[Área] ),
    SELECTEDVALUE ( Areas[Meta de Turnover] ),
    VAR PorArea =
        ADDCOLUMNS (
            VALUES ( Areas[Área] ),
            "@Meta", CALCULATE ( SELECTEDVALUE ( Areas[Meta de Turnover] ) ),
            "@Ativos", [Ativos no Fim do Período]
        )
    RETURN
        DIVIDE ( SUMX ( PorArea, [@Meta] * [@Ativos] ), SUMX ( PorArea, [@Ativos] ) )
)
```

### Orçamento de hora extra por cidade

```dax
Orçamento de Hora Extra =
VAR Meses = [Meses no Período]
RETURN
    SUMX (
        VALUES ( Areas[Área] ),
        VAR OrcamentoMensal = CALCULATE ( SUM ( Areas[Orçamento Mensal de Hora Extra] ) )
        VAR Participacao =
            DIVIDE (
                CALCULATE ( COUNTROWS ( Folha ) ),
                CALCULATE ( COUNTROWS ( Folha ), REMOVEFILTERS ( Funcionarios ) )
            )
        RETURN
            OrcamentoMensal * Meses * Participacao
    )
```

### Situação de cada área

A regra ficou assim: a área está fora da meta se o turnover passar 20% da meta ou se a hora extra passar de 115% do orçamento. Se passar só um pouco de qualquer um dos dois, fica em atenção.

```dax
Situação da Área =
IF (
    HASONEVALUE ( Areas[Área] ) && NOT ISEMPTY ( Folha ),
    VAR Turnover = [Turnover Anualizado]
    VAR Meta = [Meta de Turnover]
    VAR PctHE = [% do Orçamento de Hora Extra]
    RETURN
        SWITCH (
            TRUE (),
            Turnover > Meta * 1.2 || PctHE > 1.15, "Fora da meta",
            Turnover > Meta || PctHE > 1, "Atenção",
            "Na meta"
        )
)
```

### A linhazinha de tendência

Cada área no placar tem uma linha mostrando quantas pessoas estavam ativas no fim de cada mês. É um SVG montado pela própria medida. Usei coordenadas inteiras numa caixa de 1000 por 300 porque, com o Power BI em português, um número decimal sairia com vírgula e quebraria o SVG.

```dax
HTML Sparkline Pessoas =
VAR Meses = ADDCOLUMNS ( VALUES ( Calendario[Início do Mês] ), "@v", [Ativos no Mês] + 0 )
VAR N = COUNTROWS ( Meses )
VAR Lo = MINX ( Meses, [@v] )
VAR Hi = MAXX ( Meses, [@v] )
VAR Faixa = MAX ( Hi - Lo, Hi * 0.1 )
VAR Piso = Lo - ( Faixa - ( Hi - Lo ) ) / 2
VAR Pontos =
    IF (
        N < 2 || Faixa = 0,
        "0,150 1000,150",
        CONCATENATEX (
            ADDCOLUMNS ( Meses, "@i", RANKX ( Meses, Calendario[Início do Mês], , ASC ) - 1 ),
            INT ( ROUND ( [@i] * 1000 / ( N - 1 ), 0 ) ) & ","
                & INT ( ROUND ( 270 - ( [@v] - Piso ) * 240 / Faixa, 0 ) ),
            " ",
            Calendario[Início do Mês], ASC
        )
    )
RETURN
    "<svg class='spark' viewBox='0 0 1000 300' preserveAspectRatio='none'>"
        & "<polygon points='0,300 " & Pontos & " 1000,300'/>"
        & "<polyline points='" & Pontos & "' fill='none' stroke='#e5e5e5' stroke-width='1.5'"
        & " vector-effect='non-scaling-stroke' stroke-linejoin='round' stroke-linecap='round'/></svg>"
```

As medidas maiores, que desenham os cartões, o placar, o mapa de calor e o cabeçalho, estão dentro do arquivo do relatório.

## Conferindo a base

Antes de confiar nos números, rodei uma consulta na exibição de consulta DAX com 15 checagens: datas fora de ordem, desligamento sem motivo, pessoa repetida no mesmo mês, área na folha que não existe no cadastro e outras do tipo. Todas deram zero.

Na primeira tentativa, a checagem de desligamento antes da admissão acusou um monte de gente. Eram as pessoas que ainda trabalham na empresa. No DAX, uma data em branco conta como menor que qualquer data, então quem não tinha data de desligamento caía na regra. Resolvi comparando só quando a data existe.

| Checagem | Problemas |
| --- | ---: |
| Desligamento antes da admissão | 0 |
| Promoção antes da admissão | 0 |
| Admitido com menos de 16 anos | 0 |
| Desligado sem motivo ou tipo | 0 |
| Motivo preenchido sem desligamento | 0 |
| Nota de desempenho fora de 1 a 5 | 0 |
| Salário zerado ou negativo | 0 |
| ID de funcionário duplicado | 0 |
| Folha com funcionário fora do cadastro | 0 |
| Folha com área que não existe | 0 |
| Mesma pessoa duas vezes no mesmo mês | 0 |
| Mais de um desligamento por pessoa | 0 |
| Desligado na folha sem data no cadastro | 0 |
| Horas extras ou faltas negativas | 0 |
| Área sem meta ou orçamento | 0 |

<details>
<summary>Ver a consulta</summary>

```dax
EVALUATE
VAR DeslAntesAdm =
    COUNTROWS (
        FILTER (
            Funcionarios,
            NOT ISBLANK ( Funcionarios[Data de Desligamento] )
                && Funcionarios[Data de Desligamento] < Funcionarios[Data de Admissão]
        )
    ) + 0
VAR PromoAntesAdm =
    COUNTROWS (
        FILTER (
            Funcionarios,
            NOT ISBLANK ( Funcionarios[Data da Última Promoção] )
                && Funcionarios[Data da Última Promoção] < Funcionarios[Data de Admissão]
        )
    ) + 0
VAR AdmMenor16 =
    COUNTROWS (
        FILTER (
            Funcionarios,
            NOT ISBLANK ( Funcionarios[Data de Nascimento] )
                && DATEDIFF ( Funcionarios[Data de Nascimento], Funcionarios[Data de Admissão], YEAR ) < 16
        )
    ) + 0
VAR DeslSemMotivo =
    COUNTROWS (
        FILTER (
            Funcionarios,
            NOT ISBLANK ( Funcionarios[Data de Desligamento] )
                && ( ISBLANK ( Funcionarios[Motivo do Desligamento] ) || ISBLANK ( Funcionarios[Tipo de Desligamento] ) )
        )
    ) + 0
VAR MotivoSemDesl =
    COUNTROWS (
        FILTER (
            Funcionarios,
            ISBLANK ( Funcionarios[Data de Desligamento] )
                && NOT ISBLANK ( Funcionarios[Motivo do Desligamento] )
        )
    ) + 0
VAR NotaForaEscala =
    COUNTROWS (
        FILTER (
            Funcionarios,
            NOT ISBLANK ( Funcionarios[Nota de Desempenho] )
                && ( Funcionarios[Nota de Desempenho] < 1 || Funcionarios[Nota de Desempenho] > 5 )
        )
    ) + 0
VAR SalarioInvalido =
    COUNTROWS ( FILTER ( Funcionarios, Funcionarios[Salário] <= 0 ) ) + 0
VAR IDsDuplicados =
    COUNTROWS ( Funcionarios ) - DISTINCTCOUNT ( Funcionarios[ID Funcionário] )
VAR FolhaSemCadastro =
    COUNTROWS ( EXCEPT ( VALUES ( Folha[ID Funcionário] ), VALUES ( Funcionarios[ID Funcionário] ) ) ) + 0
VAR AreaInexistente =
    COUNTROWS ( EXCEPT ( VALUES ( Folha[Área] ), VALUES ( Areas[Área] ) ) ) + 0
VAR PessoaDuplicadaNoMes =
    COUNTROWS ( Folha ) - COUNTROWS ( SUMMARIZE ( Folha, Folha[ID Funcionário], Folha[Mês] ) )
VAR MaisDeUmDesligamento =
    COUNTROWS (
        FILTER (
            VALUES ( Folha[ID Funcionário] ),
            CALCULATE ( COUNTROWS ( Folha ), Folha[Desligamento no Mês] = "Sim" ) > 1
        )
    ) + 0
VAR DeslFolhaSemDataCadastro =
    COUNTROWS (
        FILTER (
            CALCULATETABLE ( VALUES ( Folha[ID Funcionário] ), Folha[Desligamento no Mês] = "Sim" ),
            ISBLANK (
                LOOKUPVALUE (
                    Funcionarios[Data de Desligamento],
                    Funcionarios[ID Funcionário], Folha[ID Funcionário]
                )
            )
        )
    ) + 0
VAR ValoresNegativosFolha =
    COUNTROWS ( FILTER ( Folha, Folha[Horas Extras] < 0 || Folha[Faltas] < 0 ) ) + 0
VAR AreaSemMetaOuOrcamento =
    COUNTROWS (
        FILTER ( Areas, ISBLANK ( Areas[Meta de Turnover] ) || ISBLANK ( Areas[Orçamento Mensal de Hora Extra] ) )
    ) + 0
RETURN
    UNION (
        ROW ( "Verificação", "Desligamento antes da admissão", "Problemas", DeslAntesAdm ),
        ROW ( "Verificação", "Promoção antes da admissão", "Problemas", PromoAntesAdm ),
        ROW ( "Verificação", "Admitido com menos de 16 anos", "Problemas", AdmMenor16 ),
        ROW ( "Verificação", "Desligado sem motivo ou tipo", "Problemas", DeslSemMotivo ),
        ROW ( "Verificação", "Motivo preenchido sem desligamento", "Problemas", MotivoSemDesl ),
        ROW ( "Verificação", "Nota de desempenho fora de 1 a 5", "Problemas", NotaForaEscala ),
        ROW ( "Verificação", "Salário zerado ou negativo", "Problemas", SalarioInvalido ),
        ROW ( "Verificação", "ID de funcionário duplicado", "Problemas", IDsDuplicados ),
        ROW ( "Verificação", "Folha com funcionário fora do cadastro", "Problemas", FolhaSemCadastro ),
        ROW ( "Verificação", "Folha com área que não existe", "Problemas", AreaInexistente ),
        ROW ( "Verificação", "Mesma pessoa duas vezes no mesmo mês", "Problemas", PessoaDuplicadaNoMes ),
        ROW ( "Verificação", "Mais de um desligamento por pessoa", "Problemas", MaisDeUmDesligamento ),
        ROW ( "Verificação", "Desligado na folha sem data no cadastro", "Problemas", DeslFolhaSemDataCadastro ),
        ROW ( "Verificação", "Horas extras ou faltas negativas", "Problemas", ValoresNegativosFolha ),
        ROW ( "Verificação", "Área sem meta ou orçamento", "Problemas", AreaSemMetaOuOrcamento )
    )
```

</details>

## Para abrir

Precisa do [Power BI Desktop](https://www.microsoft.com/power-platform/products/power-bi/desktop), que é gratuito para Windows. É só abrir o `Relatório_RH_Power_BI.pbix`.

Se o tema não vier aplicado, vá em Exibir, Temas, Procurar temas e escolha o `Tema Gestao de Pessoas.json`. Para trocar as cores, mude a paleta no começo do `gerar_tema_gestao_pessoas.py` e rode `python gerar_tema_gestao_pessoas.py` de novo.

```
Relatório_RH_Power_BI.pbix
Tema Gestao de Pessoas.json
gerar_tema_gestao_pessoas.py
imagens/painel.png
README.md
```

## Sobre mim

Sou o Arthur Costa Amaral Pacheco, desenvolvedor back-end PHP. No trabalho escrevo bastante SQL para relatórios de faturamento e custos, e uso o Power BI em cima desses dados. Neste projeto quis ir mais fundo na modelagem e no DAX.

[LinkedIn](https://www.linkedin.com/in/arthur-amaral7/) · [GitHub](https://github.com/Sir-Arthur7)
