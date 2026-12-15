// 버튼을 누른 순간 보이는 화면만 캡처한다. 페이지를 대신 읽거나 스크롤하지 않는다.
chrome.action.onClicked.addListener(async (tab) => {
  const { token, chatId } = await chrome.storage.local.get(["token", "chatId"]);
  if (!token || !chatId) return chrome.runtime.openOptionsPage();
  try {
    const shot = await chrome.tabs.captureVisibleTab(tab.windowId, { format: "png" });
    const form = new FormData();
    form.append("chat_id", chatId);
    form.append("caption", tab.url || "");
    form.append("photo", await (await fetch(shot)).blob(), "scrap.png");
    const r = await fetch(`https://api.telegram.org/bot${token}/sendPhoto`, { method: "POST", body: form });
    badge((await r.json()).ok ? "OK" : "ERR", tab.id);
  } catch (e) {
    console.error(e);
    badge("ERR", tab.id);
  }
});

function badge(text, tabId) {
  chrome.action.setBadgeText({ text, tabId });
  chrome.action.setBadgeBackgroundColor({ color: text === "OK" ? "#2e7d32" : "#c62828", tabId });
}
