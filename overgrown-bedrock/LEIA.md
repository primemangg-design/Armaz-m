# Overgrown Vegetation: Bedrock Unofficial (código do port)

Mod original: **yayuy** (github.com/yayuy-01/overgrown-vegetation). Port com permissão, com créditos.
Este repositório é público: não colocar aqui o jar, texturas, modelos, sons nem o .mcaddon.

Para compilar: extrair o jar do mod em `jar/`, ter `stats.json` e `capa_usuario.png` ao lado, e rodar `python3 build.py && python3 verify.py`.

## Sistemas reutilizáveis (Bedrock)
- **Menu personalizado:** marcador invisível no título + `RP/ui/server_form.json` que esconde o `long_form` e usa `server_form_factory`.
  Vários layouts = um marcador por layout. Botão precisa dos controles default/hover/pressed/**locked**. Janela com altura fixa. Ícone vazio escondido por binding.
- **Ativar RP ou BP ativa os dois:** dependência mútua nos dois manifest.json (header uuid + versão).
- **Tradução:** RawMessage `{translate, with}` no script + 29 arquivos .lang.
- **Besta/arco:** `minecraft:shooter` + `minecraft:use_modifiers` (`charge_on_draw` para besta).
