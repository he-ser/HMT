import streamlit as st
import requests
import uuid

API_BASE = "http://localhost:8000"

st.set_page_config(page_title="知识库问答", layout="wide")
st.title("私域知识库问答系统")

# ── 初始化 session 状态 ──────────────────────────────────────
if "session_id" not in st.session_state:
    # 每次打开页面生成唯一会话 ID
    st.session_state.session_id = str(uuid.uuid4())[:8]

if "messages" not in st.session_state:
    st.session_state.messages = []

# ── 侧边栏：文档管理 ─────────────────────────────────────────
with st.sidebar:
    st.header("文档管理")

    # 上传文档
    uploaded_file = st.file_uploader(
        "上传文档",
        type=["pdf", "docx", "xlsx"],
        help="支持 PDF / Word / Excel"
    )
    if uploaded_file and st.button("开始索引"):
        with st.spinner("索引中..."):
            res = requests.post(
                f"{API_BASE}/documents/upload",
                files={"file": (uploaded_file.name, uploaded_file, uploaded_file.type)}
            )
            if res.status_code == 200:
                data = res.json()
                st.success(f"完成：新增 {data['added']} 块，跳过 {data['skipped']} 块")
            else:
                st.error(f"上传失败：{res.text}")

    st.divider()

    # 已索引文档列表
    st.subheader("已索引文档")
    if st.button("刷新列表"):
        res = requests.get(f"{API_BASE}/documents/list")
        if res.status_code == 200:
            docs = res.json().get("documents", [])
            if docs:
                for doc in docs:
                    col1, col2 = st.columns([3, 1])
                    col1.write(doc["file_name"])
                    if col2.button("删除", key=doc["file_name"]):
                        requests.delete(
                            f"{API_BASE}/documents/delete",
                            json={"file_name": doc["file_name"]}
                        )
                        st.rerun()
            else:
                st.info("暂无已索引文档")

    st.divider()
    st.caption(f"会话 ID：{st.session_state.session_id}")
    if st.button("清空对话"):
        st.session_state.messages = []
        st.session_state.session_id = str(uuid.uuid4())[:8]
        st.rerun()

# ── 主区域：对话界面 ─────────────────────────────────────────

# 展示历史消息
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])
        # 助手消息展示来源
        if msg["role"] == "assistant" and msg.get("sources"):
            with st.expander("查看来源"):
                for s in msg["sources"]:
                    st.caption(f"📄 {s['file_name']}  第 {s['page']} 页  相关度 {s['score']:.2f}")

# 输入框
if query := st.chat_input("输入你的问题..."):
    # 展示用户消息
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.write(query)

    # 调用后端
    with st.chat_message("assistant"):
        with st.spinner("思考中..."):
            res = requests.post(
                f"{API_BASE}/chat",
                json={"session_id": st.session_state.session_id, "query": query}
            )
            if res.status_code == 200:
                data = res.json()
                answer = data["answer"]
                sources = data.get("sources", [])
                st.write(answer)
                if sources:
                    with st.expander("查看来源"):
                        for s in sources:
                            st.caption(f"📄 {s['file_name']}  第 {s['page']} 页  相关度 {s['score']:.2f}")
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources
                })
            else:
                st.error("请求失败，请检查后端服务是否启动")