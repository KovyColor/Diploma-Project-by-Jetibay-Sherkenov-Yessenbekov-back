// NFR-05: no hard-coded UI strings. Russian is the reference catalogue.
const ru = {
  appTitle: "Локальный ИИ-ассистент совещаний",
  skeletonNote: "Сквозной каркас: распознавание речи пока фиктивное.",
  upload: "Загрузить запись",
  title: "Название совещания",
  file: "Аудиофайл (WAV, MP3, M4A, OGG, WebM)",
  consent: "Все участники дали согласие на запись и обработку",
  submit: "Отправить",
  sending: "Отправка…",
  meetings: "Совещания",
  empty: "Пока нет совещаний.",
  transcript: "Транскрипт",
  back: "← Назад",
  status_queued: "В очереди",
  status_processing: "Обрабатывается",
  status_done: "Готово",
  status_failed: "Ошибка",
  err_consent_required: "Без согласия участников загрузка невозможна.",
  err_unsupported_media_type: "Формат файла не поддерживается.",
  err_file_too_large: "Файл слишком большой.",
  err_generic: "Не удалось выполнить запрос.",
};

type Catalogue = typeof ru;

const kk: Catalogue = {
  appTitle: "Жиналыстарға арналған жергілікті ЖИ-көмекші",
  skeletonNote: "Өтпелі қаңқа: сөйлеуді тану әзірге жалған.",
  upload: "Жазбаны жүктеу",
  title: "Жиналыс атауы",
  file: "Аудиофайл (WAV, MP3, M4A, OGG, WebM)",
  consent: "Барлық қатысушылар жазуға және өңдеуге келісім берді",
  submit: "Жіберу",
  sending: "Жіберілуде…",
  meetings: "Жиналыстар",
  empty: "Әзірге жиналыстар жоқ.",
  transcript: "Транскрипт",
  back: "← Артқа",
  status_queued: "Кезекте",
  status_processing: "Өңделуде",
  status_done: "Дайын",
  status_failed: "Қате",
  err_consent_required: "Қатысушылардың келісімінсіз жүктеуге болмайды.",
  err_unsupported_media_type: "Файл пішіміне қолдау көрсетілмейді.",
  err_file_too_large: "Файл тым үлкен.",
  err_generic: "Сұрауды орындау мүмкін болмады.",
};

const en: Catalogue = {
  appTitle: "Local AI Meeting Assistant",
  skeletonNote: "Walking skeleton: speech recognition is a fake for now.",
  upload: "Upload a recording",
  title: "Meeting title",
  file: "Audio file (WAV, MP3, M4A, OGG, WebM)",
  consent: "All participants consented to recording and processing",
  submit: "Submit",
  sending: "Sending…",
  meetings: "Meetings",
  empty: "No meetings yet.",
  transcript: "Transcript",
  back: "← Back",
  status_queued: "Queued",
  status_processing: "Processing",
  status_done: "Done",
  status_failed: "Failed",
  err_consent_required: "Upload is not possible without participants' consent.",
  err_unsupported_media_type: "This file format is not supported.",
  err_file_too_large: "The file is too large.",
  err_generic: "The request failed.",
};

export const t = { ru, kk, en };
export type Lang = keyof typeof t;
export type Key = keyof Catalogue;
