const ids = ["token", "chatId"];
chrome.storage.local.get(ids).then((v) => ids.forEach((k) => (document.getElementById(k).value = v[k] || "")));
document.getElementById("save").onclick = async () => {
  await chrome.storage.local.set(Object.fromEntries(ids.map((k) => [k, document.getElementById(k).value.trim()])));
  document.getElementById("msg").textContent = "저장했다.";
};
