/* Signposting drill — Malay opinion prompts for the speech-practice module.
   All Malay in bahasa baku (the formal register exams want, not colloquial).
   Themes mirror the speaking-room topics; soalan are lisan-style opinion
   questions whose targets are the signposting phrases ("pada pendapat
   saya", "sebagai contoh"…) a clear spoken answer actually uses. Targets
   stay 1–3 words so a spoken answer can hit them. */

const BM_DAILY_GOAL = 2;

const BM_THEMES = [
  {
    id: "alam",
    title: "Alam Sekitar",
    en: "The environment",
    soalan: [
      {
        text: "Pihak sekolah anda merancang kempen ‘Sayangi Alam Sekitar’. Berikan cadangan anda untuk menjayakan kempen ini.",
        en: "Your school is planning a ‘Care for the Environment’ campaign. Give your suggestions for making it a success.",
        targets: ["pada pendapat saya", "sebagai contoh", "di samping itu"],
      },
      {
        text: "Adakah kitar semula diamalkan oleh masyarakat di Malaysia? Berikan pandangan anda.",
        en: "Is recycling practised by Malaysian society? Give your view.",
        targets: ["pada pendapat saya", "kesan negatif", "kesimpulannya"],
      },
    ],
  },
  {
    id: "teknologi",
    title: "Teknologi",
    en: "Technology",
    soalan: [
      {
        text: "Adakah media sosial membawa lebih banyak kebaikan atau keburukan kepada pelajar? Berikan pandangan anda.",
        en: "Does social media bring more benefits or harm to students? Give your view.",
        targets: ["umumnya", "sebaliknya", "kesimpulannya"],
      },
      {
        text: "Setujukah anda telefon pintar harus dibenarkan di sekolah? Jelaskan jawapan anda.",
        en: "Do you agree that smartphones should be allowed in school? Explain your answer.",
        targets: ["pada pendapat saya", "selain itu", "oleh itu"],
      },
    ],
  },
  {
    id: "pendidikan",
    title: "Pendidikan",
    en: "Education",
    soalan: [
      {
        text: "Adakah aktiviti kokurikulum sama penting dengan pelajaran akademik? Berikan pandangan anda.",
        en: "Are co-curricular activities as important as academic work? Give your view.",
        targets: ["pertama sekali", "bukan itu sahaja", "secara keseluruhannya"],
      },
      {
        text: "Bagaimanakah cara terbaik untuk murid memahami pelajaran, bukan sekadar menghafal? Berikan cadangan anda.",
        en: "What is the best way for students to understand their lessons rather than just memorise them? Give your suggestions.",
        targets: ["pertama sekali", "sebagai contoh", "secara keseluruhannya"],
      },
    ],
  },
  {
    id: "kesihatan",
    title: "Kesihatan",
    en: "Health",
    soalan: [
      {
        text: "Bagaimanakah murid boleh mengekalkan gaya hidup sihat walaupun sibuk dengan pelajaran? Berikan cadangan anda.",
        en: "How can students maintain a healthy lifestyle despite being busy with studies? Give your suggestions.",
        targets: ["sebenarnya", "sebagai contoh", "akhir kata"],
      },
      {
        text: "Adakah media sosial menjejaskan kesihatan mental remaja? Berikan pandangan anda.",
        en: "Does social media affect teenagers’ mental health? Give your view.",
        targets: ["menurut kajian", "pada masa kini", "kesimpulannya"],
      },
    ],
  },
];
