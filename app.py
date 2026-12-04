import streamlit as st
import pandas as pd
import random
import io
from gtts import gTTS
import streamlit.components.v1 as components

# 1. 페이지 기본 설정 (최상단 배치)
st.set_page_config(page_title="나만의 영어 단어장", page_icon="📘", layout="wide")

# 2. 구글 태그 관리자(GTM) 컨테이너 삽입
def inject_gtm(gtm_id: str):
    gtm_script = f"""
    <script>
    (function(w,d,s,l,i){{
        w[l]=w[l]||[];
        w[l].push({{'gtm.start': new Date().getTime(), event:'gtm.js'}});
        var f=d.getElementsByTagName(s)[0],
            j=d.createElement(s),
            dl=l!='dataLayer'?'&l='+l:'';
        j.async=true;
        j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;
        f.parentNode.insertBefore(j,f);
    }})(window, document, 'script', 'dataLayer', '{gtm_id}');
    </script>
    """
    components.html(gtm_script, height=0, width=0)

inject_gtm("GTM-T8H6CJ6T")

# 3. CSV 파일 불러오기 (캐싱 적용으로 렌더링 속도 개선)
@st.cache_data
def load_words():
    try:
        data = pd.read_csv('toeic_words.csv', encoding='cp949')
        return data.fillna('')
    except UnicodeDecodeError:
        data = pd.read_csv('toeic_words.csv', encoding='utf-8')
        return data.fillna('')
    except FileNotFoundError:
        return None

df = load_words()
if df is None:
    st.error("`toeic_words.csv` 파일을 찾을 수 없습니다.")
    st.stop()

# 4. 세션 상태(session_state) 초기화 (방문자별 독립 세션 유지)
if 'random_words' not in st.session_state:
    st.session_state.random_words = df.sample(min(4, len(df)))
if 'expanded_card_index' not in st.session_state:
    st.session_state.expanded_card_index = -1
if 'starred_words_indices' not in st.session_state:
    st.session_state.starred_words_indices = []
if 'quiz_state' not in st.session_state:
    st.session_state.quiz_state = {
        'question_word': None,
        'options': [],
        'correct_answer': '',
        'is_answered': False,
        'selected_option': None
    }
if 'quiz_correct_count' not in st.session_state:
    st.session_state.quiz_correct_count = 0
if 'quiz_total_count' not in st.session_state:
    st.session_state.quiz_total_count = 0

# 5. 단어 카드 UI 생성 함수
def create_card(word_data, index, column, key_prefix=""):
    with column:
        with st.container(border=True):
            col_text, col_star = st.columns([0.85, 0.15])
            is_starred = index in st.session_state.starred_words_indices
            star_icon = "⭐" if is_starred else "☆"

            with col_text:
                st.markdown(
                    f"<h3 style='margin-bottom: 5px;'>{word_data['단어']}</h3>"
                    f"<p style='margin: 0;'>{word_data['뜻']}</p>",
                    unsafe_allow_html=True
                )
            
            with col_star:
                if st.button(star_icon, key=f"{key_prefix}_star_{index}"):
                    if is_starred:
                        st.session_state.starred_words_indices.remove(index)
                    else:
                        st.session_state.starred_words_indices.append(index)
                    st.rerun()

            st.markdown("<hr style='margin-top: 5px; margin-bottom: 5px; border-top: 1px solid #ddd;'>", unsafe_allow_html=True)

            if st.button('▼ 상세 보기', use_container_width=True, key=f'{key_prefix}_expand_{index}'):
                if st.session_state.expanded_card_index == index:
                    st.session_state.expanded_card_index = -1
                else:
                    st.session_state.expanded_card_index = index
            
            if st.session_state.expanded_card_index == index:
                st.write("---")
                tts = gTTS(text=str(word_data['단어']), lang='en')
                audio_bytes = io.BytesIO()
                tts.write_to_fp(audio_bytes)
                audio_bytes.seek(0)
                st.audio(audio_bytes, format="audio/mp3", autoplay=True)
                
                st.markdown(f"**예문:** {word_data['예문']}", unsafe_allow_html=True)
                st.markdown(f"**유의어:** {word_data['유의어']}", unsafe_allow_html=True)

# 6. 퀴즈 문제 생성 함수 (중복 보기 방지)
def generate_quiz():
    st.session_state.quiz_total_count += 1
    
    correct_word_data = df.sample(1).iloc[0]
    correct_answer = correct_word_data['뜻']
    
    unique_meanings = df[df['뜻'] != correct_answer]['뜻'].drop_duplicates()
    incorrect_options = unique_meanings.sample(min(3, len(unique_meanings))).tolist()
    
    options = incorrect_options + [correct_answer]
    random.shuffle(options)
    
    st.session_state.quiz_state = {
        'question_word': correct_word