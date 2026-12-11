import streamlit.components.v1 as components

def show_chatbot():
    components.html("""
    <link rel="stylesheet" href="https://vdk-viber-runtime-prod.bot.botpress.host/edge/webchat.css" />
<script src="https://vdk-viber-runtime-prod.bot.botpress.host/edge/webchat.js"></script>
<script>
  fetch("https://vdk-viber-runtime-prod.bot.botpress.host/edge/bots/0f202e83-fd90-4d7a-9f5f-21a06baa29a0/config")
    .then((res) => res.json())
    .then(({ webchat }) =>
      VdkEdgeWebchat.mount({ ...webchat, mode: "bubble", baseUrl: "https://vdk-viber-runtime-prod.bot.botpress.host", botId: "0f202e83-fd90-4d7a-9f5f-21a06baa29a0" })
    )
</script>
    """, height=800)
