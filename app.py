import streamlit as st
from PIL import Image, ImageDraw
import io
from streamlit_image_coordinates import streamlit_image_coordinates

st.set_page_config(page_title="Editor Visual", layout="wide")
st.title("✂️ Editor de Webtoons/Imagens")

# --- GERENCIAMENTO DE MEMÓRIA ---
if 'pedacos' not in st.session_state:
    st.session_state.pedacos = {}
if 'contador_juncao' not in st.session_state:
    st.session_state.contador_juncao = 1
if 'last_coords' not in st.session_state:
    st.session_state.last_coords = None

# --- UPLOAD ---
arquivo_upload = st.file_uploader("Envie sua imagem original", type=["png", "jpg", "jpeg"])

if arquivo_upload is not None and len(st.session_state.pedacos) == 0:
    imagem = Image.open(arquivo_upload).convert("RGBA")
    st.session_state.pedacos['Imagem_Original'] = imagem

if len(st.session_state.pedacos) > 0:
    st.divider()
    
    # ==========================================
    # 1. GALERIA (Miniaturas no topo - BEM PEQUENAS)
    # ==========================================
    st.markdown("### 🖼️ Galeria")
    
    # 8 colunas garantem que as imagens fiquem bem pequenas e organizadas
    colunas_galeria = st.columns(8) 
    
    for i, (nome, img) in enumerate(st.session_state.pedacos.items()):
        with colunas_galeria[i % 8]:
            # Criamos uma miniatura quadrada perfeita pegando o topo da imagem
            w, h = img.size
            tamanho_corte = min(w, h, 300) 
            thumb = img.crop((0, 0, w, tamanho_corte)) # Corta um quadrado
            thumb.thumbnail((120, 120)) # Reduz para ficar "mini"
            
            st.image(thumb, caption=f"{w}x{h}px", use_container_width=True)
            
            # Botões lado a lado apenas com emojis para economizar espaço vertical
            c1, c2 = st.columns(2)
            with c1:
                if st.button("✂️", key=f"edit_{nome}", help="Cortar esta imagem"):
                    st.session_state.select_corte = nome
                    st.session_state.last_coords = None
                    if "num_pos" in st.session_state: del st.session_state.num_pos
                    st.rerun()
            with c2:
                buf = io.BytesIO()
                img.save(buf, format="PNG")
                st.download_button("⬇️", data=buf.getvalue(), file_name=f"{nome}.png", mime="image/png", key=f"dl_{nome}", help="Baixar")

    st.divider()
    
    # ==========================================
    # 2. ABAS DE EDIÇÃO
    # ==========================================
    aba_cortar, aba_juntar = st.tabs(["✂️ Cortar", "🧩 Juntar"])
    
    with aba_cortar:
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.subheader("Controle")
            
            lista_nomes = list(st.session_state.pedacos.keys())
            if "select_corte" not in st.session_state or st.session_state.select_corte not in lista_nomes:
                st.session_state.select_corte = lista_nomes[0]
                
            nome_selecionado = st.selectbox("Imagem na mesa:", lista_nomes, key="select_corte")
            imagem_atual = st.session_state.pedacos[nome_selecionado]
            largura, altura = imagem_atual.size
            
            direcao = st.radio("Direção:", ["Horizontal ↔️", "Vertical ↕️"])
            posicao_max = altura if "Horizontal" in direcao else largura
            
            if "num_pos" not in st.session_state:
                st.session_state.num_pos = posicao_max // 2
            else:
                st.session_state.num_pos = max(1, min(st.session_state.num_pos, posicao_max - 1))
            
            placeholder_input = st.empty()
            
            if st.button("Fazer o Corte!", type="primary"):
                posicao = st.session_state.num_pos
                if "Vertical" in direcao:
                    box1, box2 = (0, 0, posicao, altura), (posicao, 0, largura, altura)
                else:
                    box1, box2 = (0, 0, largura, posicao), (0, posicao, largura, altura)
                    
                st.session_state.pedacos[f"{nome_selecionado}_A"] = imagem_atual.crop(box1)
                st.session_state.pedacos[f"{nome_selecionado}_B"] = imagem_atual.crop(box2)
                del st.session_state.pedacos[nome_selecionado]
                
                st.session_state.select_corte = f"{nome_selecionado}_B"
                st.session_state.last_coords = None 
                del st.session_state.num_pos
                st.rerun()

        with col2:
            st.subheader("Pré-visualização (Clique preciso)")
            
            # TRUQUE DE MESTRE PARA PRECISÃO E VELOCIDADE:
            # Reduzimos a imagem no servidor ANTES de mandar para o navegador.
            largura_maxima = 500
            fator_escala = largura_maxima / largura if largura > largura_maxima else 1.0
            
            largura_preview = int(largura * fator_escala)
            altura_preview = int(altura * fator_escala)
            
            preview_leve = imagem_atual.resize((largura_preview, altura_preview), Image.Resampling.LANCZOS)
            draw = ImageDraw.Draw(preview_leve)
            
            posicao_desenho_preview = int(st.session_state.num_pos * fator_escala)
            
            if "Vertical" in direcao:
                draw.line([(posicao_desenho_preview, 0), (posicao_desenho_preview, altura_preview)], fill="red", width=3)
            else:
                draw.line([(0, posicao_desenho_preview), (largura_preview, posicao_desenho_preview)], fill="red", width=3)
            
            # Mostra a imagem leve (não vai travar e o navegador entende a proporção perfeitamente)
            coords = streamlit_image_coordinates(
                preview_leve, 
                key=f"click_{nome_selecionado}",
                use_column_width=True 
            )
            
            if coords is not None and coords != st.session_state.last_coords:
                st.session_state.last_coords = coords
                click_pos_preview = coords['y'] if "Horizontal" in direcao else coords['x']
                
                # Desfaz a escala matematicamente para achar o pixel exato da imagem gigante
                click_pos_real = int(click_pos_preview / fator_escala)
                
                st.session_state.num_pos = max(1, min(click_pos_real, posicao_max - 1))
                st.rerun()

        with placeholder_input:
            st.number_input("Ajuste fino do Pixel:", min_value=1, max_value=posicao_max - 1, key="num_pos")

    # ==========================================
    # ABA JUNTAR
    # ==========================================
    with aba_juntar:
        col_j1, col_j2 = st.columns([1, 2])
        
        with col_j1:
            st.subheader("Controles")
            lista_imagens = list(st.session_state.pedacos.keys())
            
            if len(lista_imagens) >= 2:
                img1_nome = st.selectbox("Imagem 1:", lista_imagens, index=0)
                img2_nome = st.selectbox("Imagem 2:", lista_imagens, index=1)
                
                posicao_juncao = st.radio("Como colar?", ["Embaixo (Vertical)", "Ao lado (Horizontal)"])
                
                if st.button("Colar!", type="primary"):
                    img1 = st.session_state.pedacos[img1_nome]
                    img2 = st.session_state.pedacos[img2_nome]
                    
                    if "Embaixo" in posicao_juncao:
                        w_final = max(img1.width, img2.width)
                        h_final = img1.height + img2.height
                        nova = Image.new('RGBA', (w_final, h_final), (0, 0, 0, 0))
                        nova.paste(img1, (0, 0))
                        nova.paste(img2, (0, img1.height))
                    else:
                        w_final = img1.width + img2.width
                        h_final = max(img1.height, img2.height)
                        nova = Image.new('RGBA', (w_final, h_final), (0, 0, 0, 0))
                        nova.paste(img1, (0, 0))
                        nova.paste(img2, (img1.width, 0))
                    
                    novo_nome = f"Juncao_{st.session_state.contador_juncao}"
                    st.session_state.pedacos[novo_nome] = nova
                    st.session_state.contador_juncao += 1
                    
                    del st.session_state.pedacos[img1_nome]
                    if img1_nome != img2_nome:
                        del st.session_state.pedacos[img2_nome]
                        
                    st.rerun()
            else:
                st.info("Você precisa ter pelo menos 2 imagens na galeria.")
                
    st.divider()
    if st.button("🗑️ Limpar Tudo e Recomeçar", type="secondary"):
        st.session_state.clear()
        st.rerun()
