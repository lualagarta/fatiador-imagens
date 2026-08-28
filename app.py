import streamlit as st
from PIL import Image, ImageDraw
import io
from streamlit_image_coordinates import streamlit_image_coordinates

st.set_page_config(page_title="Editor Visual", layout="wide")
st.title("✂️ Editor Visual: Cortar e Juntar")

if 'pedacos' not in st.session_state:
    st.session_state.pedacos = {}

if 'contador_juncao' not in st.session_state:
    st.session_state.contador_juncao = 1

arquivo_upload = st.file_uploader("Envie sua imagem original", type=["png", "jpg", "jpeg"])

if arquivo_upload is not None and len(st.session_state.pedacos) == 0:
    imagem = Image.open(arquivo_upload).convert("RGBA")
    st.session_state.pedacos['Imagem_Original'] = imagem

if len(st.session_state.pedacos) > 0:
    st.divider()
    
    aba_cortar, aba_juntar = st.tabs(["✂️ Cortar Imagem", "🧩 Juntar Imagens"])
    
    # ==========================================
    # ABA 1: CORTAR (Agora com Clique Direto)
    # ==========================================
    with aba_cortar:
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.subheader("Controles de Corte")
            nome_selecionado = st.selectbox(
                "Selecione a imagem para cortar:", 
                list(st.session_state.pedacos.keys()),
                key="select_corte"
            )
            imagem_atual = st.session_state.pedacos[nome_selecionado]
            largura, altura = imagem_atual.size
            
            direcao = st.radio("Direção do corte:", ["Horizontal ↔️ (Cima/Baixo)", "Vertical ↕️ (Esquerda/Direita)"])
            
            # Caixa de digitação manual do pixel
            posicao_max = altura if "Horizontal" in direcao else largura
            posicao = st.number_input(
                "Posição do corte (Clique na imagem ao lado ou digite o pixel):", 
                min_value=1, 
                max_value=posicao_max - 1, 
                value=posicao_max // 2,
                key="num_pos" # Esta chave conecta o input com o estado do Streamlit
            )
                
            if st.button("Fazer o Corte!", type="primary"):
                if "Vertical" in direcao:
                    box1, box2 = (0, 0, posicao, altura), (posicao, 0, largura, altura)
                else:
                    box1, box2 = (0, 0, largura, posicao), (0, posicao, largura, altura)
                    
                parte1 = imagem_atual.crop(box1)
                parte2 = imagem_atual.crop(box2)
                
                st.session_state.pedacos[f"{nome_selecionado}_A"] = parte1
                st.session_state.pedacos[f"{nome_selecionado}_B"] = parte2
                del st.session_state.pedacos[nome_selecionado]
                st.rerun()

        with col2:
            st.subheader("Pré-visualização (Clique para marcar)")
            st.caption("👆 Passe o mouse e clique no quadro para posicionar a linha vermelha de corte.")
            
            # Desenha a linha vermelha na posição atual antes de exibir
            preview = imagem_atual.copy()
            draw = ImageDraw.Draw(preview)
            
            if "Vertical" in direcao:
                draw.line([(posicao, 0), (posicao, altura)], fill="red", width=6)
            else:
                draw.line([(0, posicao), (largura, posicao)], fill="red", width=6)
            
            # Exibe a imagem de forma interativa para capturar o clique
            coords = streamlit_image_coordinates(preview, key=f"click_{nome_selecionado}")
            
            # Se o usuário clicou na imagem, atualiza o valor da caixa de texto e recarrega
            if coords is not None:
                click_pos = coords['y'] if "Horizontal" in direcao else coords['x']
                if st.session_state.num_pos != click_pos:
                    st.session_state.num_pos = click_pos
                    st.rerun()

    # ==========================================
    # ABA 2: JUNTAR (Inalterada)
    # ==========================================
    with aba_juntar:
        col_j1, col_j2 = st.columns([1, 2])
        
        with col_j1:
            st.subheader("Controles de Junção")
            lista_imagens = list(st.session_state.pedacos.keys())
            
            if len(lista_imagens) >= 2:
                img1_nome = st.selectbox("Imagem 1 (Primeira):", lista_imagens, index=0)
                img2_nome = st.selectbox("Imagem 2 (Segunda):", lista_imagens, index=1)
                
                posicao_juncao = st.radio(
                    "Como deseja colar a Imagem 2?", 
                    ["Embaixo da Imagem 1 (Vertical)", "Ao lado da Imagem 1 (Horizontal)"]
                )
                
                if st.button("Colar Imagens!", type="primary"):
                    img1 = st.session_state.pedacos[img1_nome]
                    img2 = st.session_state.pedacos[img2_nome]
                    
                    if "Embaixo" in posicao_juncao:
                        largura_final = max(img1.width, img2.width)
                        altura_final = img1.height + img2.height
                        nova_imagem = Image.new('RGBA', (largura_final, altura_final), (0, 0, 0, 0))
                        nova_imagem.paste(img1, (0, 0))
                        nova_imagem.paste(img2, (0, img1.height))
                    else:
                        largura_final = img1.width + img2.width
                        altura_final = max(img1.height, img2.height)
                        nova_imagem = Image.new('RGBA', (largura_final, altura_final), (0, 0, 0, 0))
                        nova_imagem.paste(img1, (0, 0))
                        nova_imagem.paste(img2, (img1.width, 0))
                    
                    novo_nome = f"Juncao_{st.session_state.contador_juncao}"
                    st.session_state.pedacos[novo_nome] = nova_imagem
                    st.session_state.contador_juncao += 1
                    
                    del st.session_state.pedacos[img1_nome]
                    if img1_nome != img2_nome:
                        del st.session_state.pedacos[img2_nome]
                        
                    st.rerun()
            else:
                st.info("Você precisa ter pelo menos duas imagens na galeria para poder juntá-las.")

    st.divider()
    
    # ==========================================
    # GALERIA DE DOWNLOADS
    # ==========================================
    st.subheader("Sua Galeria (Imagens Prontas)")
    colunas_galeria = st.columns(3)
    
    for i, (nome, img) in enumerate(st.session_state.pedacos.items()):
        with colunas_galeria[i % 3]:
            st.image(img, caption=f"{nome} ({img.size[0]}x{img.size[1]} px)", use_container_width=True)
            
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            
            st.download_button(
                label=f"Baixar {nome}",
                data=buf.getvalue(),
                file_name=f"{nome}.png",
                mime="image/png",
                key=f"dl_{nome}"
            )
            
    if st.button("Limpar Tudo e Começar de Novo", type="secondary"):
        st.session_state.pedacos = {}
        st.rerun()
