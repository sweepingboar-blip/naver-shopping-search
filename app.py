import streamlit as st
import requests
import re
# 1. HTML 태그 제거 함수=
def clean_html_tags(text):
    if not text: return ""
    clean = re.compile('<.*?>')
    return re.sub(clean, '', text)

# 2. 페이지 설정 (모바일 최적화 layout)
st.set_page_config(page_title="모바일 쇼핑 검색", page_icon="📱", layout="wide")

# 3. API 키 불러오기
try:
    CLIENT_ID = st.secrets["NAVER_CLIENT_ID"].strip()
    CLIENT_SECRET = st.secrets["NAVER_CLIENT_SECRET"].strip()
except KeyError:
    st.error("🔑 '.streamlit/secrets.toml' 키를 확인해주세요.")
    st.stop()

# --- 세션 상태 초기화 ---
if 'all_items' not in st.session_state: st.session_state.all_items = []
if 'page_start' not in st.session_state: st.session_state.page_start = 1
if 'last_query' not in st.session_state: st.session_state.last_query = ""
if 'wishlist' not in st.session_state: st.session_state.wishlist = []

# 4. 사이드바 (모바일에서는 왼쪽 상단 화살표를 눌러야 나옵니다)
with st.sidebar:
    st.header("⚙️ 설정")
    sort_options = {"인기순": "sim", "비싼순": "dsc", "싼순": "asc", "최신순": "date"}
    selected_sort = st.selectbox("정렬 기준", list(sort_options.keys()))
    
    st.write("---")
    st.subheader("💰 가격 필터 (직접 입력)")
    min_price = st.number_input("최소 금액", min_value=0, value=0, step=1000)
    max_price = st.number_input("최대 금액", min_value=0, value=2000000, step=1000)
    
    st.write("---")
    st.header("❤️ 위시리스트")
    if not st.session_state.wishlist:
        st.write("찜한 상품이 없어요.")
    else:
        for wish in st.session_state.wishlist:
            st.caption(f"📍 {wish['title'][:25]}...")
        if st.button("목록 비우기"):
            st.session_state.wishlist = []
            st.rerun()

# 5. 메인 화면 UI (모바일 가독성 강조)
st.title("📱 스마트 쇼핑 검색")

# 검색창 영역 (모바일에서는 세로로 배치되는 경우가 많아 컬럼 조절)
query = st.text_input("검색어 입력", placeholder="예: 무선 이어폰", label_visibility="collapsed")
search_clicked = st.button("🔍 검색 시작", use_container_width=True)

def fetch_data(q, start):
    url = "https://openapi.naver.com/v1/search/shop.json"
    headers = {"X-Naver-Client-Id": CLIENT_ID, "X-Naver-Client-Secret": CLIENT_SECRET}
    params = {"query": q, "display": 20, "start": start, "sort": sort_options[selected_sort]}
    res = requests.get(url, headers=headers, params=params)
    return res.json().get("items", []) if res.status_code == 200 else []

if search_clicked or (query and query != st.session_state.last_query):
    st.session_state.all_items = fetch_data(query, 1)
    st.session_state.page_start = 21
    st.session_state.last_query = query

# 7. 결과 출력
if st.session_state.all_items:
    filtered = [i for i in st.session_state.all_items if min_price <= int(i['lprice']) <= max_price]

    if filtered:
        # 모바일 요약 정보
        m1, m2 = st.columns(2)
        m1.metric("상품수", f"{len(filtered)}개")
        m2.metric("최저가", f"{min([int(i['lprice']) for i in filtered]):,}원")
        
        # 상품 리스트 (모바일은 1열 또는 2열이 적당함)
        for idx, item in enumerate(filtered):
            with st.container():
                c1, c2 = st.columns([1, 2])
                with c1:
                    st.image(item["image"], use_container_width=True)
                with c2:
                    title = clean_html_tags(item["title"])
                    st.markdown(f"**{title}**")
                    st.markdown(f"### {int(item['lprice']):,}원")
                    
                    # 버튼들 가로 배치
                    bc1, bc2 = st.columns(2)
                    bc1.link_button("🌐 구매", item["link"], use_container_width=True)
                    if bc2.button("❤️ 찜", key=f"w_{idx}", use_container_width=True):
                        if item not in st.session_state.wishlist:
                            st.session_state.wishlist.append({'title': title})
                            st.toast("위시리스트 추가!")
            st.write("---")

        if st.button("결과 더보기 ➕", use_container_width=True):
            new = fetch_data(st.session_state.last_query, st.session_state.page_start)
            st.session_state.all_items.extend(new)
            st.session_state.page_start += 20
            st.rerun()