[Wiki Home](Home.md) · [Sobre o repositório](about.md) · [Desenvolvimento](development.md)

# Marca e media kit

![Doctoralia Scrapper: da avaliação à resposta, no automático](assets/brand/banner.png)

A identidade do Doctoralia Scrapper: o símbolo, as cores, a tipografia, os ícones e as artes prontas para README, site e redes. Todos os arquivos estão em [`docs/assets/brand/`](assets/brand/logo.svg) e no media kit que o site publica em `assets/brand/doctoralia-scrapper-media-kit.zip`.

## Conceito

Um balão de avaliação atravessado por uma linha de pulso, com uma estrela.

- **Balão**: a avaliação do paciente e a resposta do profissional.
- **Pulso**: a área da saúde e o monitoramento contínuo.
- **Estrela**: a nota, o resultado que o produto ajuda a cuidar.

Assinatura: **Da avaliação à resposta, no automático.**

A marca é própria. Ela não usa o logo, as cores nem a tipografia da Doctoralia.

## Logo

| Arquivo | Uso |
| --- | --- |
| ![Logo para fundo claro](assets/brand/logo.svg) | [`logo.svg`](assets/brand/logo.svg): versão principal, para fundos claros. |
| [`logo-dark.svg`](assets/brand/logo-dark.svg) | Versão para fundos escuros (texto claro). |
| [`wordmark.svg`](assets/brand/wordmark.svg), [`wordmark-dark.svg`](assets/brand/wordmark-dark.svg) | Só o nome, quando o símbolo já aparece ao lado. |

## Símbolo

| Arquivo | Uso |
| --- | --- |
| [`mark.svg`](assets/brand/mark.svg) | Ícone do aplicativo, com fundo e cantos arredondados. |
| [`mark-maskable.svg`](assets/brand/mark-maskable.svg) | Ícone *maskable* (Android, PWA): fundo até a borda, arte dentro da zona segura de 80%. |
| [`mark-light.svg`](assets/brand/mark-light.svg), [`mark-dark.svg`](assets/brand/mark-dark.svg) | Símbolo sem fundo, para fundos claros e escuros. |
| [`mark-mono-black.svg`](assets/brand/mark-mono-black.svg), [`mark-mono-white.svg`](assets/brand/mark-mono-white.svg) | Uma cor só: impressão, carimbo, marca d'água. |
| [`favicon.svg`](assets/brand/favicon.svg), [`favicon.ico`](assets/brand/favicon.ico) | Desenho simplificado para 16 a 48 px. |

Regras de uso:

- Deixe ao redor do logo um espaço livre igual à altura da estrela.
- Altura mínima: 24 px para o logo, 16 px para o símbolo (use o favicon abaixo de 32 px).
- Não distorça, não gire, não troque as cores de partes do símbolo e não aplique sombra.
- Sobre foto ou fundo colorido, use a versão de uma cor.

## Cores

| Nome | Hex | Uso |
| --- | --- | --- |
| Ink | `#0B1F2A` | Texto, fundos escuros, o balão em fundo claro. |
| Ink 2 | `#12303F` | Gradiente do ícone, superfícies sobre Ink. |
| Lagoon | `#146C94` | Cor de ação e de links em fundo claro. |
| Aqua | `#7FD1EC` | Destaque e links em fundo escuro. |
| Amber | `#F4B740` | A estrela, o botão principal, pequenos realces. |
| Paper | `#F7F5EF` | Fundo claro, texto em fundo escuro. |

Contraste (WCAG 2.2): Ink sobre Paper 15,5:1; Paper sobre Lagoon 5,3:1; Aqua sobre Ink 9,8:1; Ink sobre Amber 9,4:1. Amber não é cor de texto sobre Paper (1,7:1): use-o como fundo ou como forma.

## Tipografia

| Papel | Fonte | Pesos | Licença |
| --- | --- | --- | --- |
| Títulos | [Bricolage Grotesque](https://fonts.google.com/specimen/Bricolage+Grotesque) | 600, 700, 800 | SIL OFL 1.1 |
| Texto e interface | [Geist](https://fonts.google.com/specimen/Geist) | 400, 500, 600 | SIL OFL 1.1 |
| Código | [Geist Mono](https://fonts.google.com/specimen/Geist+Mono) | 400, 500 | SIL OFL 1.1 |

O site serve as fontes do próprio domínio (`site/public/assets/fonts/`, com os textos das licenças). Nas artes em SVG o texto é convertido em curvas, então elas aparecem iguais em qualquer lugar.

## Ícones

Dezesseis ícones de linha, em grade de 24 px, traço de 1,75 e pontas arredondadas. Eles usam `currentColor`, então herdam a cor do texto.

- Arquivos individuais: `docs/assets/brand/icons/<nome>.svg`.
- Sprite: [`icons.svg`](assets/brand/icons.svg), usado com `<svg><use href="icons.svg#nome"/></svg>`.

Nomes: `api`, `bell`, `chart`, `clock`, `collect`, `container`, `dashboard`, `database`, `pulse`, `queue`, `reply`, `robot`, `send`, `shield`, `star`, `workflow`.

## Artes prontas

| Arquivo | Tamanho | Uso |
| --- | --- | --- |
| [`banner.png`](assets/brand/banner.png) | 1600×480 | Topo do README e da documentação. |
| [`og-image.png`](assets/brand/og-image.png) | 1200×630 | Preview de links do site (Open Graph). |
| [`social-preview.png`](assets/brand/social-preview.png) | 1280×640 | Preview social do repositório no GitHub. |
| [`art/hero.jpg`](assets/brand/art/hero.jpg) | 1536×1024 | Ilustração principal: avaliações entram, respostas saem. |
| [`art/og-background.jpg`](assets/brand/art/og-background.jpg) | 1536×1024 | Fundo das artes de preview. |
| [`art/texture.jpg`](assets/brand/art/texture.jpg) | 1536×1024 | Fundo discreto para seções escuras. |
| `icon-192.png`, `icon-512.png`, `icon-maskable-512.png`, `apple-touch-icon.png` | 192, 512, 512, 180 | Ícones de aplicativo. |

![Preview de links do site](assets/brand/og-image.png)

As três ilustrações em `art/` foram geradas por IA a partir de uma direção de arte escrita para o projeto e revisadas à mão. O logo, os ícones e os diagramas são vetores desenhados para o projeto.

## Diagramas

[`architecture.svg`](assets/architecture.svg) e [`telegram-flow.svg`](assets/telegram-flow.svg) seguem a mesma paleta e as mesmas fontes, com o texto em curvas.

![Arquitetura da stack](assets/architecture.svg)

## Gerar os PNGs de novo

Os PNGs saem dos SVGs com `rsvg-convert` (librsvg) e ImageMagick:

```bash
cd docs/assets/brand
rsvg-convert og-image.svg -o og-image.png
rsvg-convert social-preview.svg -o social-preview.png
rsvg-convert banner.svg -o banner.png
rsvg-convert -w 180 -h 180 mark-maskable.svg -o apple-touch-icon.png
rsvg-convert -w 192 mark.svg -o icon-192.png
rsvg-convert -w 512 mark.svg -o icon-512.png
rsvg-convert -w 512 mark-maskable.svg -o icon-maskable-512.png
for size in 16 32 48; do rsvg-convert -w "$size" favicon.svg -o "/tmp/favicon-$size.png"; done
magick /tmp/favicon-16.png /tmp/favicon-32.png /tmp/favicon-48.png favicon.ico
```

O dashboard usa cópias desses arquivos em `src/static/` (`logo.svg`, `logo-dark.svg`, `icon*.svg`, `favicon.*`, `apple-touch-icon.svg`). Ao mudar a marca, atualize os dois lugares.

## Uso por terceiros

Você pode usar o logo e as artes para falar do projeto: artigos, apresentações, tutoriais e links. Não use a marca de um jeito que sugira que o seu produto é o Doctoralia Scrapper ou que o projeto endossa o seu produto.

## Aviso

Projeto independente de código aberto. Não é afiliado, patrocinado nem endossado pela Doctoralia ou pelo grupo Docplanner. "Doctoralia" é marca de seus titulares e aparece no nome apenas para descrever a compatibilidade do software.
