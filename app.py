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
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({{
        'event': 'streamlit_page_load',
        'page_location': 'https://my-toeicvocabularybook-app.streamlit.app/',
        'page_title': '나만의 영어 단어장'
    }});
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
        'question_word': correct_word_data['단어'],
        'options': options,
        'correct_answer': correct_answer,
        'is_answered': False,
        'selected_option': None
    }

# ==================================================
# 사이드바 메뉴와 페이지 구성
# ==================================================
with st.sidebar:
    st.header("메뉴")
    menu_selection = st.radio("이동", ["오늘의 단어", "별표 단어장", "전체 단어장", "퀴즈"])

if menu_selection == "오늘의 단어":
    st.title('나만의 영어 단어장')
    
    if st.button('🔄 단어 새로고침', key='refresh_btn'):
        st.session_state.random_words = df.sample(min(4, len(df)))
        st.session_state.expanded_card_index = -1

    st.subheader('오늘의 단어 4개')

    col1, col2 = st.columns(2)
    for i in range(len(st.session_state.random_words)):
        original_index = st.session_state.random_words.iloc[i].name
        target_col = col1 if i % 2 == 0 else col2
        create_card(st.session_state.random_words.iloc[i], original_index, target_col, key_prefix="today")

elif menu_selection == "별표 단어장":
    st.title("별표 단어장")
    
    starred_indices = [idx for idx in st.session_state.starred_words_indices if idx in df.index]
    if starred_indices:
        starred_words_df = df.loc[starred_indices]
        st.subheader(f"총 {len(starred_words_df)}개의 단어")
        
        col1, col2 = st.columns(2)
        for i, (index, row) in enumerate(starred_words_df.iterrows()):
            target_col = col1 if i % 2 == 0 else col2
            create_card(row, index, target_col, key_prefix="starred")
    else:
        st.info("아직 별표 표시한 단어가 없습니다. '오늘의 단어'나 '전체 단어장'에서 ☆ 버튼을 눌러 추가해 보세요.")

elif menu_selection == "전체 단어장":
    st.title("전체 단어장")
    
    search_query = st.text_input("🔍 단어 또는 뜻 검색", placeholder="검색어를 입력하세요...")
    if search_query:
        filtered_df = df[
            df['단어'].str.contains(search_query, case=False, na=False) |
            df['뜻'].str.contains(search_query, case=False, na=False)
        ]
    else:
        filtered_df = df

    st.subheader(f"총 {len(filtered_df)}개의 단어")
    
    col1, col2 = st.columns(2)
    for i, (index, row) in enumerate(filtered_df.iterrows()):
        target_col = col1 if i % 2 == 0 else col2
        create_card(row, index, target_col, key_prefix="all")

elif menu_selection == "퀴즈":
    st.title("퀴즈")

    if not st.session_state.quiz_state['question_word']:
        generate_quiz()

    st.subheader(f"문제 {st.session_state.quiz_total_count}")
    st.markdown(f"### **{st.session_state.quiz_state['question_word']}**")

    for idx, option in enumerate(st.session_state.quiz_state['options']):
        if st.button(option, key=f"quiz_opt_{idx}", use_container_width=True):
            if not st.session_state.quiz_state['is_answered']:
                st.session_state.quiz_state['is_answered'] = True
                st.session_state.quiz_state['selected_option'] = option
                if option == st.session_state.quiz_state['correct_answer']:
                    st.session_state.quiz_correct_count += 1
                st.rerun()
    
    # 정답/오답 피드백 고정 표시
    if st.session_state.quiz_state['is_answered']:
        if st.session_state.quiz_state['selected_option'] == st.session_state.quiz_state['correct_answer']:
            st.success("정답입니다! 🎉")
        else:
            st.error(f"오답입니다. 정답은 '{st.session_state.quiz_state['correct_answer']}'입니다.")
    
    st.write(f"현재 점수: **{st.session_state.quiz_correct_count} / {st.session_state.quiz_total_count}**")

    if st.session_state.quiz_state['is_answered']:
        if st.button('다음 문제 ➡️', key='next_quiz_btn'):
            generate_quiz()
            st.rerun()