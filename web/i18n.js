window.voxPictaLanguage = (() => {
  const messages = {
    ja: {
      title: "Vox Picta — 歌声を、絵に。",
      description: "歌唱動画や音声をブラウザ内で解析し、声の特徴から一枚の絵をつくります。",
      language: "表示言語",
      home: "Vox Picta — サンプルに戻る",
      leaveMic: "マイク入力を中止してサンプルに戻りますか？",
      leaveProcessing: "作品の生成を中止してサンプルに戻りますか？",
      deviceOnly: "ファイルは端末内で処理",
      heading: "歌声を、絵に。",
      introduction: "歌唱動画や音声から、声の高さ、強弱、響きを色と筆跡に変えます。",
      pickRecording: "動画・音声を選ぶ",
      startMic: "マイクで歌う",
      stopMic: "停止して絵にする",
      cancelMic: "キャンセル",
      micPrivacy: "音声は端末内で処理し、作品ができたら破棄します。共有するのは作品名入りのPNG画像とサイトのURLです。",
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
      durationNote: "短い声の検出は音質に、長時間の処理は端末の性能に左右されます。",
      formatsLabel: "対応形式",
      formats: "MP4、MOV、M4V、WebM、MKV、3GP、WAV、MP3、M4A、FLAC、OGG",
      dropRecording: "ここにドラッグ＆ドロップ",
      noUpload: "アップロードなし",
      privacyNote: "動画や声は、お使いのパソコンやスマホの中だけで使います。",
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
      gallery: "作品プレビュー",
      sample: "サンプル",
      sampleArtist: "歌唱: 斎藤さい (GitHub: sai8951, Twitter: @sai_e1113)",
      sampleAlt: "Happy Birthday Vox-Pictaのサンプル画像",
      generated: "生成結果",
      generatedAlt: "選んだ歌声から生成した色と筆跡の絵",
      silentAlt: "白地に「人の声が聴こえない」と書かれた画像",
      silentLabel: "人の声が聴こえない",
      editTitle: "保存する作品名（拡張子を除く）",
      savePng: "PNGを保存",
      share: "シェア",
      shareArt: "作品をシェア",
      shareSite: "Vox Pictaを紹介",
      siteHelp: "公開サイトのURLを共有します。Xでは #vox_picta も入ります。作品や作品名は含まれません。",
      shareX: "Xでシェア",
      shareOther: "アプリで共有",
      shareHelp: "Xではクリップボードにコピーされた画像を投稿欄に貼り付けてください。Instagramでは画像を保存してから投稿します。",
      shareMobile: "「アプリで共有」から直接シェアできます。X・Instagramでは保存した画像を選んで投稿してください。",
      shareMobileSave: "X・Instagramでは保存した画像を選んで投稿してください。",
      attachX: "Xの投稿欄で、保存した作品名入りのPNGを選んでください。",
      openX: "Xの投稿画面を開く",
      openInstagram: "Instagramを開く",
      instagramHelp: "保存した作品名入りのPNGをInstagramで選んでください。",
      copyImage: "画像をコピー",
      imageCopied: "作品名入りのPNGをコピーしました。",
      pasteX: "画像をコピーしました。Xの投稿欄に貼り付けてください。貼り付けられない場合は「画像を保存」から添付できます。",
      copyFailed: "画像をコピーできませんでした。「画像を保存」でPNGを保存し、投稿に添付してください。",
      shareUnavailable: "この端末では画像を直接共有できません。「画像を保存」をお試しください。",
      saveShare: "画像を保存",
      copyUrl: "サイトURLをコピー",
      copied: "サイトURLをコピーしました。",
      manualCopy: "表示されたURLを選択してコピーしてください。",
      shareError: "シェア用PNGを作成できませんでした。もう一度お試しください。",
      readingAudio: "音声を読み取っています…",
      loadingDecoder: "動画・音声のデコーダーを準備しています…",
      loadingEngine: "解析エンジンを準備しています…",
      analyzing: "歌声の高さ・強弱・響きを解析しています…",
      painting: "色と筆跡を重ねています…",
      ready: "作品ができました。",
      silentReady: "人の声を検出できませんでした。お知らせのPNGを保存できます。",
      zeroReady: "入力は無音でした。お知らせのPNGを保存できます。",
      micOverrun: "音声の処理が追いつきませんでした。他のアプリを閉じてお試しください。",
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
      deviceOnly: "Files stay on your device",
      heading: "Turn your voice into art.",
      introduction: "Turn the pitch, dynamics, and tone of your singing into colors and brushstrokes.",
      pickRecording: "Choose video or audio",
      startMic: "Sing into your mic",
      stopMic: "Stop and make art",
      cancelMic: "Cancel",
      micPrivacy: "Your audio stays on this device and is discarded after painting. Share sends the titled PNG and site URL.",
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
      briefTime: "From 0.1 s",
      oneSong: "One song",
      songTime: "About 5 min",
      longVoice: "Long takes",
      longTime: "Around 15 min",
      durationNote: "Short sounds need clear audio. Longer sessions depend on your device’s performance.",
      formatsLabel: "Supported formats",
      formats: "MP4, MOV, M4V, WebM, MKV, 3GP, WAV, MP3, M4A, FLAC, OGG",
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
      gallery: "Artwork preview",
      sample: "Sample",
      sampleArtist: "Sung by me (GitHub: sai8951, Twitter: @sai_e1113)",
      sampleAlt: "A sample image for Happy Birthday Vox-Picta",
      generated: "Your artwork",
      generatedAlt: "A painting generated from your voice",
      silentAlt: "The words 'No voice detected' on a white background",
      silentLabel: "No voice detected",
      editTitle: "Edit the download name without the file extension",
      savePng: "Save PNG",
      share: "Share",
      shareArt: "Share your artwork",
      shareSite: "Share Vox Picta",
      siteHelp: "Share the site URL, plus #vox_picta on X. Your painting and its title stay private.",
      shareX: "Share on X",
      shareOther: "Share via app",
      shareHelp: "On X, paste the image from your clipboard into your post. For Instagram, save the image first.",
      shareMobile: "Use Share via app to share directly. For X and Instagram, select the saved image when posting.",
      shareMobileSave: "For X and Instagram, select the saved image when posting.",
      attachX: "Select the saved PNG with its title when composing your post on X.",
      openX: "Open X composer",
      openInstagram: "Open Instagram",
      instagramHelp: "Select the saved PNG with its title in Instagram.",
      copyImage: "Copy image",
      imageCopied: "Copied the titled PNG.",
      pasteX: "Image copied. Paste it into your post on X. If pasting is unavailable, use Save image and attach the PNG.",
      copyFailed: "Couldn’t copy the image. Choose Save image and attach the PNG to your post.",
      shareUnavailable: "This device can’t share the image directly. Try Save image.",
      saveShare: "Save image",
      copyUrl: "Copy site URL",
      copied: "Site URL copied.",
      manualCopy: "Select and copy the URL shown above.",
      shareError: "Couldn't create the PNG for sharing. Please try again.",
      readingAudio: "Reading audio…",
      loadingDecoder: "Preparing the audio decoder…",
      loadingEngine: "Starting the analysis engine…",
      analyzing: "Analyzing pitch, dynamics, and tone…",
      painting: "Painting with colors and brushstrokes…",
      ready: "Your artwork is ready.",
      silentReady: "No voice was detected. You can save the message as a PNG.",
      zeroReady: "The input was silent. You can save the message as a PNG.",
      micOverrun: "Audio processing fell behind. Close other apps and try again.",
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
