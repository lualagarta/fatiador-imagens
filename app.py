import streamlit as st
from PIL import Image, ImageDraw
import io
from streamlit_image_coordinates import streamlit_image_coordinates

st.set_page_config(page_title="Editor Visual", layout="wide")
st.title("✂️ Editor Visual: Cortar e Juntar")

# --- GERENCIAMENTO DE MEMÓRIA ---
if 'pedacos' not in st.session_state:
    st.session_state.pedacos = {}
if 'corte_contador' not in st.session_state:
    st.session_state.corte_contador = 1
if 'last_coords' not in st.session_state:
    st.session_state.last_coords = None
if 'ultimo_upload' not in st.session_state:
    st.session_state.ultimo_upload = None

# ==========================================
# ABAS DO EDITOR
# ==========================================
aba_cortar, aba_juntar = st.tabs(["✂️ Cortar Imagem", "🧩 Juntar Imagens"])

# ==========================================
# ABA 1: CORTAR
# ==========================================
with aba_cortar:
    st.subheader("1. Envie a imagem para cortar")
    
    arquivo_upload = st.file_uploader("Upload da imagem gigante", type=["png", "jpg", "jpeg"], key="up_cortar")

    # NOVA LÓGICA DE UPLOAD: Percebe quando você manda um arquivo diferente
    if arquivo_upload is not None and arquivo_upload.name != st.session_state.ultimo_upload:
        imagem = Image.open(arquivo_upload).convert("RGBA")
        nome_original = arquivo_upload.name.rsplit('.', 1)[0]
        
        # Se você upar a mesma imagem de novo, ele adiciona um número pra não dar erro
        nome_final = nome_original
        contador = 1
        while nome_final in st.session_state.pedacos:
            nome_final = f"{nome_original}_v{contador}"
            contador += 1
            
        st.session_state.pedacos[nome_final] = imagem
        st.session_state.ultimo_upload = arquivo_upload.name
        
        # Já joga a imagem nova que acabou de subir direto pra mesa de corte!
        st.session_state.imagem_foco = nome_final 
        st.session_state.last_coords = None
        if "num_pos" in st.session_state: 
            del st.session_state.num_pos
        st.rerun()

    if len(st.session_state.pedacos) > 0:
        st.divider()
        
        # GALERIA MINIATURAS
        st.markdown("### 🖼️ Galeria de Cortes")
        colunas_galeria = st.columns(8) 
        
        for i, (nome, img) in enumerate(st.session_state.pedacos.items()):
            with colunas_galeria[i % 8]:
                w, h = img.size
                tamanho_corte = min(w, h, 300) 
                thumb = img.crop((0, 0, w, tamanho_corte))
                thumb.thumbnail((120, 120))
                
                st.image(thumb, caption=f"{nome}", use_container_width=True)
                
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("✂️", key=f"edit_{nome}", help="Cortar esta imagem"):
                        st.session_state.imagem_foco = nome
                        st.session_state.last_coords = None
                        if "num_pos" in st.session_state: del st.session_state.num_pos
                        st.rerun()
                with c2:
                    buf = io.BytesIO()
                    img.save(buf, format="PNG")
                    st.download_button("⬇️", data=buf.getvalue(), file_name=f"{nome}.png", mime="image/png", key=f"dl_{nome}", help="Baixar")

        st.divider()
        
        # MESA DE EDIÇÃO
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.subheader("Controle")
            
            lista_nomes = list(st.session_state.pedacos.keys())
            
            if "imagem_foco" not in st.session_state or st.session_state.imagem_foco not in lista_nomes:
                st.session_state.imagem_foco = lista_nomes[0]
                
            index_foco = lista_nomes.index(st.session_state.imagem_foco)
                
            nome_selecionado = st.selectbox("Imagem na mesa:", lista_nomes, index=index_foco)
            st.session_state.imagem_foco = nome_selecionado
            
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
                    
                parte1 = imagem_atual.crop(box1)
                parte2 = imagem_atual.crop(box2)
                
                base_nome = nome_selecionado.replace("_resto", "").split("_corte")[0]
                
                nome_p1 = f"{base_nome}_corte{st.session_state.corte_contador}"
                nome_p2 = f"{base_nome}_resto"
                
                st.session_state.pedacos[nome_p1] = parte1
                st.session_state.pedacos[nome_p2] = parte2
                st.session_state.corte_contador += 1
                
                del st.session_state.pedacos[nome_selecionado]
                
                st.session_state.imagem_foco = nome_p2
                st.session_state.last_coords = None 
                del st.session_state.num_pos
                st.rerun()

            if st.button("🗑️ Limpar Tudo e Recomeçar", type="secondary"):
                st.session_state.clear()
                st.rerun()

        with col2:
            st.subheader("Pré-visualização do Corte")
            
            modo_view = st.radio("Modo de tela:", ["📱 Ajustar pro Celular", "💻 Tamanho Real (100% Preciso)"], horizontal=True)
            st.caption("👆 Clique no quadro onde deseja cortar.")
            
            preview = imagem_atual.copy()
            draw = ImageDraw.Draw(preview)
            posicao_desenho = st.session_state.num_pos
            
            if "Vertical" in direcao:
                draw.line([(posicao_desenho, 0), (posicao_desenho, altura)], fill="red", width=8)
            else:
                draw.line([(0, posicao_desenho), (largura, posicao_desenho)], fill="red", width=8)
            
            if "Celular" in modo_view:
                largura_alvo = 350
                if largura > largura_alvo:
                    fator = largura_alvo / largura
                    l_nova = largura_alvo
                    a_nova = int(altura * fator)
                    preview_render = preview.resize((l_nova, a_nova), Image.Resampling.LANCZOS)
                else:
                    fator = 1.0
                    preview_render = preview
            else:
                fator = 1.0
                preview_render = preview

            coords = streamlit_image_coordinates(
                preview_render, 
                key=f"click_{nome_selecionado}_{modo_view}"
            )
            
            if coords is not None and coords != st.session_state.last_coords:
                st.session_state.last_coords = coords
                click_pos = coords['y'] if "Horizontal" in direcao else coords['x']
                click_real = int(click_pos / fator)
                st.session_state.num_pos = max(1, min(click_real, posicao_max - 1))
                st.rerun()

        with placeholder_input:
            st.number_input("Ajuste fino (px):", min_value=1, max_value=posicao_max - 1, key="num_pos")

# ==========================================
# ABA 2: JUNTAR (NOVA E INDEPENDENTE)
# ==========================================
with aba_juntar:
    st.subheader("🧩 Juntar Imagens Externas")
    st.markdown("Faça o upload de **múltiplas imagens** aqui para colá-las em um único arquivo comprido.")
    
    arquivos_juntar = st.file_uploader(
        "Selecione as imagens para juntar:", 
        type=["png", "jpg", "jpeg"], 
        accept_multiple_files=True, 
        key="up_juntar"
    )
    
    if arquivos_juntar:
        direcao_juntar = st.radio("Como colar as imagens?", ["Uma embaixo da outra (Tira Vertical)", "Lado a Lado (Horizontal)"])
        
        if st.button("Juntar Todas as Imagens!", type="primary"):
            
            arquivos_juntar = sorted(arquivos_juntar, key=lambda x: x.name)
            imagens_juntar = [Image.open(f).convert("RGBA") for f in arquivos_juntar]
            
            if "embaixo" in direcao_juntar:
                w_final = max(img.width for img in imagens_juntar)
                h_final = sum(img.height for img in imagens_juntar)
                nova_imagem = Image.new('RGBA', (w_final, h_final), (0, 0, 0, 0))
                y_offset = 0
                for img in imagens_juntar:
                    nova_imagem.paste(img, (0, y_offset))
                    y_offset += img.height
            else:
                w_final = sum(img.width for img in imagens_juntar)
                h_final = max(img.height for img in imagens_juntar)
                nova_imagem = Image.new('RGBA', (w_final, h_final), (0, 0, 0, 0))
                x_offset = 0
                for img in imagens_juntar:
                    nova_imagem.paste(img, (x_offset, 0))
                    x_offset += img.width
            
            st.success("Tira gerada com sucesso! Veja a prévia abaixo e clique para baixar.")
            
            largura_preview = min(w_final, 600)
            fator_preview = largura_preview / w_final
            altura_preview = int(h_final * fator_preview)
            preview_junta = nova_imagem.resize((largura_preview, altura_preview))
            
            st.image(preview_junta, caption=f"Imagem Final ({w_final}x{h_final} px)")
            
            buf_junta = io.BytesIO()
            nova_imagem.save(buf_junta, format="PNG")
            st.download_button(
                label="⬇️ Baixar Imagem Completa", 
                data=buf_junta.getvalue(), 
                file_name="Tira_Completa_Juntada.png", 
                mime="image/png",
                use_container_width=True
            )
