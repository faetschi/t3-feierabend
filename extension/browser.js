mountFeierabend({
  load: async () => (await chrome.storage.local.get("config")).config,
  save: (config) => chrome.storage.local.set({ config }),
  subscribe: (notify) =>
    chrome.storage.onChanged.addListener((changes, area) => {
      if (area === "local" && changes.config) notify(changes.config.newValue);
    }),
  request: (message) => chrome.runtime.sendMessage(message),
});
