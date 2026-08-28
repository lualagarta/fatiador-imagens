import streamlit as st
from PIL import Image, ImageDraw
import io
from streamlit_image_coordinates import streamlit_image_coordinates

st.set_page_config(page_title="Editor Visual", layout="wide")
st.title("✂️ Editor Visual: Cortar e Juntar")

# --- GERENCIAMENTO DE MEMÓRIA ---
if 'pedacos' not in st.session_state:
    st.session_state.pedacos = {}

if 'contador_juncao' not in st.session_state:
    st.session_state.contador_juncao = 1
    
# Usado para guardar o último clique e impedir que o Streamlit fique em loop
if 'last_coords' not in st.session_state:
    st.session_state.last_coords = None

# --- UPLOAD ---
arquivo_upload = st.file_uploader("Envie sua imagem original", type=["png", "jpg", "jpeg"])

if arquivo_upload is not None and len(st.session_state.pedacos) == 0:
    imagem = Image.open(arquivo_upload).convert("RGBA")
    st.session_state.pedacos['Imagem_Original'] = imagem

if len(st.session_state.pedacos) > 0:
    st.divider()
    
    aba_cortar, aba_juntar = st.tabs(["✂️ Cortar Imagem", "🧩 Juntar Imagens"])
    
    # ==========================================
    # ABA 1: CORTAR (Agora sem erros de Session State)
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
            
            posicao_max = altura if "Horizontal" in direcao else largura
            
            # Checa se o número de corte atual faz sentido para a imagem selecionada. 
            # Se não existir ou for maior que a imagem (ex: trocou de imagem grande pra pequena), reseta pro meio.
            if "num_pos" not in st.session_state:
                st.session_state.num_pos = posicao_max // 2
            else:
                st.session_state.num_pos = max(1, min(st.session_state.num_pos, posicao_max - 1))
            
            # TRUQUE MÁGICO: Cria um "espaço reservado" para a caixa de input. 
            # Não desenhamos ela agora para não estourar o erro do Streamlit.
            placeholder_input = st.empty()
            
            if st.button("Fazer o Corte!", type="primary"):
                # Pega a posição diretamente da memória onde o clique salvou
                posicao = st.session_state.num_pos
                
                if "Vertical" in direcao:
                    box1, box2 = (0, 0, posicao, altura), (posicao, 0, largura, altura)
                else:
                    box1, box2 = (0, 0, largura, posicao), (0, posicao, largura, altura)
                    
                parte1 = imagem_atual.crop(box1)
                parte2 = imagem_atual.crop(box2)
                
                st.session_state.pedacos[f"{nome_selecionado}_A"] = parte1
                st.session_state.pedacos[f"{nome_selecionado}_B"] = parte2
                del st.session_state.pedacos[nome_selecionado]
                
                # Limpa a memória do último clique para as novas partes
                st.session_state.last_coords = None 
                st.rerun()

        with col2:
            st.subheader("Pré-visualização (Clique para marcar)")
            st.caption("👆 Passe o mouse e clique no quadro para posicionar a linha vermelha.")
            
            preview = imagem_atual.copy()
            draw = ImageDraw.Draw(preview)
            
            # Puxa onde a linha deve ser desenhada
            posicao_desenho = st.session_state.num_pos
            
            if "Vertical" in direcao:
                draw.line([(posicao_desenho, 0), (posicao_desenho, altura)], fill="red", width=6)
            else:
                draw.line([(0, posicao_desenho), (largura, posicao_desenho)], fill="red", width=6)
            
            # Processa o clique do usuário na imagem ANTES de desenhar o input de números
            coords = streamlit_image_coordinates(preview, key=f"click_{nome_selecionado}")
            
            # Se o usuário clicou em um lugar novo:
            if coords is not None and coords != st.session_state.last_coords:
                st.session_state.last_coords = coords
                click_pos = coords['y'] if "Horizontal" in direcao else coords['x']
                
                # Salva o novo local do clique na memória e recarrega a página
                st.session_state.num_pos = max(1, min(click_pos, posicao_max - 1))
                st.rerun()

        # Agora sim! Desenhamos o Input de Números preenchendo aquele espaço vazio que deixamos na coluna 1.
        # Como ele é desenhado por último, ele não dá conflito com a atualização do clique da imagem.
        with placeholder_input:
            st.number_input(
                "Posição do corte (Digite ou clique na imagem):", 
                min_value=1, 
                max_value=posicao_max - 1,
                key="num_pos" # Como tem a mesma chave da memória, ele sincroniza automaticamente.
            )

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
