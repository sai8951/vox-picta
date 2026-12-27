window.voxPictaLanguage = (() => {
  const messages = {
    ja: {
      title: "Vox Picta — 歌声を、絵に。",
      description: "歌唱動画や音声をブラウザ内で解析し、声の特徴から一枚の絵をつくります。",
      language: "表示言語",
      home: "Vox Picta — サンプルに戻る",
      leaveMic: "マイク入力を中止してサンプルに戻りますか？",
      leaveProcessing: "作品の生成を中止してサンプルに戻りますか？",
      creatorName: "斎藤さい",
      deviceOnly: "ファイルは端末内で処理",
      heading: "歌声を、絵に。",
      introduction: "音声の特徴を、色と筆跡で表現します。",
      pickRecording: "動画・音声を選ぶ",
      startMic: "マイクで歌う",
      stopMic: "停止して絵にする",
      cancelMic: "キャンセル",
      micPrivacy: "音声は端末内で処理し、作品ができたら破棄します。\n保存やシェアに音声は含まれません。",
      micPermission: "ブラウザに表示されるマイクの使用を許可してください。",
      micRecording: "マイク入力中です。歌い終わったら「停止して絵にする」を押してください。",
      micFinishing: "マイクの音声を処理しています…",
      micCancelled: "マイク入力をキャンセルしました。",
      micName: "マイクの歌声",
      micUnavailable: "この環境ではマイクを使えません。HTTPSの公開ページかローカルプレビューで開いてください。",
      micDenied: "マイクの使用が許可されていません。ブラウザのマイク設定を確認してください。",
      micInputError: "マイクを開けませんでした。マイクが接続されているか確認してください。",
      micRecordingError: "マイクの音声を取得できませんでした。もう一度お試しください。",
      durationLabel: "音声の長さの目安",
      briefVoice: "ひと声",
      briefTime: "0.1秒から",
      oneSong: "おすすめ",
      songTime: "1曲・約5分",
      longVoice: "長めの音声",
      longTime: "15分程度",
      durationNote: "短い声の検出は音質に\n長時間の処理は端末の性能に左右されます。",
      formatsLabel: "対応形式:",
      formats: "MP4、MOV、M4V、WebM、MKV、\n3GP、WAV、MP3、M4A、FLAC、OGG",
      dropRecording: "ここにドラッグ＆ドロップ",
      noUpload: "アップロードなし",
      privacyNote: "動画や声はお使いのパソコンやスマホの中だけで使います。",
      recordingGuide: "スマホで録った音声も使えます",
      iphone: "iPhoneのボイスメモ",
      iphoneSave: "録音の「…」から「共有」→「“ファイル”に保存」を選びます。「このiPhone内」などを選んで「保存」を押します。",
      android: "Androidの録音アプリ",
      androidSave: "録音アプリの「保存」や「共有」から、録音を音声ファイルとしてスマホに保存します。Pixelでは録音を長押しして「共有」→「ファイル」→「音声」を選びます。",
      guideBefore: "保存したら、このページの",
      guideButton: "「動画・音声を選ぶ」",
      guideAfter: "を押して、保存した録音ファイルを選びます。",
      audioOnly: "動画は音声トラックのみを使います。",
      libraries: "使用ライブラリ",
      librariesTitle: "使用ライブラリ — Vox Picta",
      backToStudio: "Vox Pictaに戻る",
      license: "ライセンス",
      licenseInfo: "ライセンスの説明",
      sourceCode: "ソース",
      release: "配布元",
      sample: "サンプル作品",
      // sampleArtist: "歌唱: 斎藤さい (GitHub: sai8951, Twitter: @sai_e1113)",
      sampleArtist: "歌唱: 斎藤さい (GitHub: sai8951)",
      sampleAlt: "Happy Birthday Vox-Pictaのサンプル画像",
      generated: "あなたの作品",
      generatedAlt: "選んだ歌声から生成した色と筆跡の絵",
      silentAlt: "白地に「人の声が聴こえない」と書かれた画像",
      silentLabel: "人の声が聴こえない",
      editTitle: "作品名を編集（拡張子を除く）",
      saveShare: "保存 / シェア",
      namedSave: "クリックで作品を保存",
      closeShare: "閉じる",
      sharePreview: "作品名入りのシェア用PNG",
      preparing: "作品名入りのPNGを準備中…",
      clickHint: "作品をクリックして原寸保存",
      galleryTouchHint: "作品を長押しして原寸保存",
      touchHint: "作品を長押しして原寸保存",
      shareImage: "画像を共有",
      titleQuotes: "『』",
      introduce: "Vox Pictaを紹介",
      copySite: "URLをコピー",
      copyLink: "投稿文をコピー",
      copied: "コピーしました。",
      manualCopy: "上のテキストを選択してコピーしてください。",
      shareX: "Xでシェア",
      attachHint: "保存した作品を投稿に添付してください。",
      unsupported: "この環境では共有できません",
      shareError: "シェア用PNGを作成できませんでした。",
      readingAudio: "音声を読み取っています…",
      loadingDecoder: "動画・音声のデコーダーを準備しています…",
      loadingEngine: "解析エンジンを準備しています…",
      analyzing: "歌声の高さ・強弱・響きを解析しています…",
      painting: "色と筆跡を重ねています…",
      ready: "作品ができました。",
      silentReady: "人の声を検出できませんでした。",
      zeroReady: "入力は無音でした。",
      micOverrun: "音声の処理が追いつきませんでした。他のアプリを閉じてお試しください。",
      unsupportedFormat: "このファイル形式には対応していません。",
      emptyFile: "空のファイルです。録画または録音したファイルを選んでください。",
      unsupportedBrowser: "このブラウザでは音声を解析できません。最近のSafari、Chrome、Firefoxなどをお試しください。",
      decoderError: "音声デコーダーを読み込めませんでした。接続を確認し、もう一度お試しください。",
      unreadableAudio: "このファイルから音声を読み取れませんでした。別の動画や音声ファイルをお試しください。",
      engineError: "解析エンジンを読み込めませんでした。接続を確認してください。ローカルプレビューでは、web/ではなくビルド済みのdist/を配信してください。",
      artworkError: "作品を生成できませんでした。接続を確認するか、短い音声でもう一度お試しください。",
      fileError: "ファイルの処理に失敗しました。",
    },
    en: {
      title: "Vox Picta — Turn your voice into art",
      description: "Turn your singing voice into a painting right in your browser.",
      language: "Interface language",
      home: "Vox Picta — Return to the sample",
      leaveMic: "Stop using the microphone and return to the sample?",
      leaveProcessing: "Stop creating this painting and return to the sample?",
      creatorName: "Saitou Sai",
      deviceOnly: "Files stay on your device",
      heading: "Turn your voice into art.",
      introduction: "Your voice, expressed in color and brushstrokes.",
      pickRecording: "Choose video or audio",
      startMic: "Sing into your mic",
      stopMic: "Stop and make art",
      cancelMic: "Cancel",
      micPrivacy: "Your audio stays on this device and is discarded after painting. Saved and shared images contain no audio.",
      micPermission: "Allow microphone access when your browser asks.",
      micRecording: "Your mic is on. Select Stop and make art when you finish singing.",
      micFinishing: "Processing audio from your mic…",
      micCancelled: "Microphone input was canceled.",
      micName: "Live voice",
      micUnavailable: "The microphone is unavailable here. Open the HTTPS site or the local preview.",
      micDenied: "Microphone access was denied. Check your browser's microphone settings.",
      micInputError: "Couldn't open the microphone. Check that your microphone is connected.",
      micRecordingError: "Couldn't get audio from your mic. Please try again.",
      durationLabel: "Suggested Audio Duration",
      briefVoice: "One note",
      briefTime: "From 0.1 sec",
      oneSong: "One song",
      songTime: "Around 5 min",
      longVoice: "Long takes",
      longTime: "Around 15 min",
      durationNote: "Short sounds need clear audio.\nLonger sessions depend on your device’s performance.",
      formatsLabel: "Formats:",
      formats: "MP4, MOV, M4V, WebM, MKV,\n3GP, WAV, MP3, M4A, FLAC, OGG",
      dropRecording: "Drag and drop a file here",
      noUpload: "No uploads",
      privacyNote: "Your video and voice stay on your computer or phone.",
      recordingGuide: "Phone recordings work too",
      iphone: "Voice Memos on iPhone",
      iphoneSave: "Open your recording, tap More (…), then tap Share → Save to Files. Choose a location such as On My iPhone and tap Save.",
      android: "Recording apps on Android",
      androidSave: "Use Save or Share in your recording app to save an audio file to your phone. On Pixel, touch and hold the recording, then choose Share → File → Audio.",
      guideBefore: "Back on this page, use ",
      guideButton: "Choose video or audio",
      guideAfter: " to select the recording you saved.",
      audioOnly: "For video files, Vox Picta uses the audio track.",
      libraries: "Third-party libraries",
      librariesTitle: "Third-party libraries — Vox Picta",
      backToStudio: "Back to Vox Picta",
      license: "License",
      licenseInfo: "License information",
      sourceCode: "Source code",
      release: "Release",
      sample: "Sample Artwork",
      // sampleArtist: "Sung by me (GitHub: sai8951, Twitter: @sai_e1113)",
      sampleArtist: "Sung by me (GitHub: sai8951)",
      sampleAlt: "A sample image for Happy Birthday Vox-Picta",
      generated: "Your Artwork",
      generatedAlt: "A painting generated from your voice",
      silentAlt: "The words 'No voice detected' on a white background",
      silentLabel: "No voice detected",
      editTitle: "Edit the artwork title without the file extension",
      saveShare: "Save / Share",
      namedSave: "Click to save as",
      closeShare: "Close",
      sharePreview: "Full-resolution artwork with title and site URL",
      preparing: "Preparing the titled PNG…",
      clickHint: "Click the artwork to save it at full resolution",
      galleryTouchHint: "Long-press to save",
      touchHint: "Long-press the artwork to save it at full resolution",
      shareImage: "Share image",
      titleQuotes: "“”",
      introduce: "Share Vox Picta",
      copySite: "Copy URL",
      copyLink: "Copy post text",
      copied: "Copied.",
      manualCopy: "Select and copy the text above.",
      shareX: "Share on X",
      attachHint: "Attach your saved artwork to your post.",
      unsupported: "Sharing unavailable",
      shareError: "Couldn’t create the titled PNG.",
      readingAudio: "Reading audio…",
      loadingDecoder: "Preparing the audio decoder…",
      loadingEngine: "Starting the analysis engine…",
      analyzing: "Analyzing pitch, dynamics, and tone…",
      painting: "Painting with colors and brushstrokes…",
      ready: "Your artwork is ready.",
      silentReady: "No voice was detected.",
      zeroReady: "The input was silent.",
      micOverrun: "Audio processing fell behind. Close other apps and try again.",
      unsupportedFormat: "This file format is not supported.",
      emptyFile: "This file is empty. Choose a video or audio recording.",
      unsupportedBrowser: "This browser can't process the audio. Try a recent version of Safari, Chrome, or Firefox.",
      decoderError: "The audio decoder couldn't load. Check your connection and try again.",
      unreadableAudio: "Couldn't read the audio in this file. Try a different video or audio recording.",
      engineError: "The analysis engine couldn't load. Check your connection. For local preview, serve the built dist/ folder instead of web/.",
      artworkError: "Couldn't create the artwork. Check your connection or try a shorter performance.",
      fileError: "Couldn't process this file.",
    },
  };

  const LANGUAGE_KEY = "vox-picta-language";
  const LANGUAGE_CHANGE = "voxpictalanguagechange";

  function initialLanguage() {
    try {
      const saved = localStorage.getItem(LANGUAGE_KEY);
      if (saved === "ja" || saved === "en") return saved;
    } catch {
      // The language switch still works when browser storage is unavailable.
    }
    return navigator.language?.toLowerCase().split("-")[0] === "ja" ? "ja" : "en";
  }

  let language = initialLanguage();

  function text(key) {
    return messages[language][key];
  }

  const languageButtons = document.querySelectorAll("button[data-language]");

  function updateLanguage() {
    document.documentElement.lang = language;
    for (const element of document.querySelectorAll("[data-i18n]")) {
      element.textContent = text(element.dataset.i18n);
    }
    for (const element of document.querySelectorAll("[data-i18n-label]")) {
      element.setAttribute("aria-label", text(element.dataset.i18nLabel));
    }
    for (const image of document.querySelectorAll("img[data-i18n-alt]")) {
      image.alt = text(image.dataset.i18nAlt);
    }
    for (const element of document.querySelectorAll("meta[data-i18n-content]")) {
      element.content = text(element.dataset.i18nContent);
    }
    for (const button of languageButtons) {
      button.setAttribute("aria-pressed", String(button.dataset.language === language));
    }
  }

  for (const button of languageButtons) {
    button.addEventListener("click", () => {
      language = button.dataset.language;
      try {
        localStorage.setItem(LANGUAGE_KEY, language);
      } catch {
        // Keep the choice for the current page even when storage is blocked.
      }
      updateLanguage();
      document.dispatchEvent(new Event(LANGUAGE_CHANGE));
    });
  }

  updateLanguage();

  if (location.protocol === "file:") {
    document.querySelector("#recording").disabled = true;
    document.querySelector("#choose").setAttribute("aria-disabled", "true");
    document.querySelector("#record-mic").disabled = true;
  }

  return { LANGUAGE_CHANGE, text };
})();
