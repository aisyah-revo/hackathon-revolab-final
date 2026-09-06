/* Belajar BM — lesson content for the BM module.
   All Malay in bahasa baku (the formal register exams want, not colloquial).
   Themes mirror the speaking-room topics; kata kunci build topical vocabulary, frasa
   berguna are the discourse phrases that upgrade a spoken answer, soalan are
   lisan-style opinion questions whose targets are phrases a good answer
   actually uses. Targets stay 1–3 words so a spoken answer can hit them. */

const BM_DAILY_GOAL = 2;

const BM_THEMES = [
  {
    id: "alam",
    title: "Alam Sekitar",
    en: "The environment",
    kata: [
      { bm: "pencemaran", en: "pollution", ayat: "Pencemaran udara di bandar-bandar besar semakin meruncing." },
      { bm: "pembuangan sampah", en: "waste disposal", ayat: "Pembuangan sampah yang tidak terurus mencemarkan sungai kita." },
      { bm: "pemanasan global", en: "global warming", ayat: "Pemanasan global menyebabkan cuaca yang tidak menentu." },
      { bm: "kitar semula", en: "recycling", ayat: "Kita digalakkan membuat kitar semula di rumah." },
      { bm: "tenaga boleh baharu", en: "renewable energy", ayat: "Tenaga boleh baharu seperti solar lebih mesra alam." },
      { bm: "hutan simpan", en: "forest reserve", ayat: "Hutan simpan mesti dilindungi daripada pembalakan haram." },
      { bm: "kesan negatif", en: "negative impact", ayat: "Sampah plastik memberi kesan negatif kepada hidupan laut." },
      { bm: "kebersihan alam sekitar", en: "environmental cleanliness", ayat: "Kebersihan alam sekitar ialah tanggungjawab bersama." },
    ],
    frasa: [
      { bm: "pada pendapat saya", en: "in my opinion", bila: "untuk memulakan pendapat awak" },
      { bm: "sebagai contoh", en: "for example", bila: "sebelum memberi bukti atau hujah" },
      { bm: "di samping itu", en: "in addition", bila: "untuk merangkai poin seterusnya" },
      { bm: "kesimpulannya", en: "in conclusion", bila: "untuk menutup jawapan awak" },
    ],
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
    kata: [
      { bm: "teknologi maklumat", en: "information technology", ayat: "Teknologi maklumat mengubah cara kita belajar." },
      { bm: "media sosial", en: "social media", ayat: "Media sosial menjadi platform utama golongan muda." },
      { bm: "keselamatan siber", en: "cybersecurity", ayat: "Keselamatan siber penting untuk melindungi data peribadi." },
      { bm: "ketagihan gajet", en: "gadget addiction", ayat: "Ketagihan gajet boleh menjejaskan prestasi murid." },
      { bm: "kemudahan dalam talian", en: "online facilities", ayat: "Kemudahan dalam talian memudahkan urusan harian." },
      { bm: "kepintaran buatan", en: "artificial intelligence", ayat: "Kepintaran buatan kini digunakan dalam pendidikan." },
      { bm: "jurang digital", en: "the digital gap", ayat: "Jurang digital wujud antara bandar dan luar bandar." },
      { bm: "kesan sampingan", en: "side effects", ayat: "Penggunaan skrin yang berlebihan membawa kesan sampingan." },
    ],
    frasa: [
      { bm: "umumnya", en: "generally", bila: "untuk membuat pernyataan umum" },
      { bm: "selain itu", en: "besides that", bila: "untuk menambah hujah baharu" },
      { bm: "oleh itu", en: "therefore", bila: "untuk menyatakan kesimpulan logik" },
      { bm: "sebaliknya", en: "on the contrary", bila: "untuk membandingkan dua keadaan" },
    ],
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
    kata: [
      { bm: "ilmu", en: "knowledge", ayat: "Ilmu lebih bernilai daripada harta." },
      { bm: "sekolah berasrama", en: "boarding school", ayat: "Sekolah berasrama melatih murid berdikari." },
      { bm: "kokurikulum", en: "co-curricular activities", ayat: "Aktiviti kokurikulum membina kemahiran kepimpinan." },
      { bm: "pengajian tinggi", en: "higher education", ayat: "Ramai pelajar meneruskan pengajian tinggi selepas SPM." },
      { bm: "disiplin", en: "discipline", ayat: "Disiplin ialah kunci kejayaan dalam pelajaran." },
      { bm: "hafalan", en: "memorisation", ayat: "Hafalan sahaja tidak cukup untuk memahami sesuatu konsep." },
      { bm: "bakat", en: "talent", ayat: "Setiap murid mempunyai bakat yang berbeza." },
      { bm: "pembelajaran dalam talian", en: "online learning", ayat: "Pembelajaran dalam talian menjadi norma sejak pandemik." },
    ],
    frasa: [
      { bm: "pertama sekali", en: "first of all", bila: "untuk memulakan hujah pertama" },
      { bm: "bukan itu sahaja", en: "not only that", bila: "untuk menambah poin yang lebih kuat" },
      { bm: "dalam hal ini", en: "in this matter", bila: "untuk memfokuskan isu yang dibincangkan" },
      { bm: "secara keseluruhannya", en: "on the whole", bila: "untuk merumuskan keseluruhan jawapan" },
    ],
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
    kata: [
      { bm: "gaya hidup sihat", en: "a healthy lifestyle", ayat: "Gaya hidup sihat bermula dengan pemakanan seimbang." },
      { bm: "pemakanan seimbang", en: "a balanced diet", ayat: "Pemakanan seimbang memberi tenaga untuk sepanjang hari." },
      { bm: "senaman", en: "exercise", ayat: "Senaman tiga kali seminggu cukup untuk kekal sihat." },
      { bm: "tekanan", en: "stress", ayat: "Tekanan boleh menjejaskan kesihatan mental murid." },
      { bm: "penyakit berjangkit", en: "infectious disease", ayat: "Penyakit berjangkit mudah merebak melalui sentuhan." },
      { bm: "kebersihan diri", en: "personal hygiene", ayat: "Kebersihan diri mencegah jangkitan kuman." },
      { bm: "tidur yang cukup", en: "enough sleep", ayat: "Tidur yang cukup meningkatkan tumpuan dalam kelas." },
      { bm: "kesihatan mental", en: "mental health", ayat: "Kesihatan mental sama penting dengan kesihatan fizikal." },
    ],
    frasa: [
      { bm: "menurut kajian", en: "according to research", bila: "untuk memetik bukti atau data" },
      { bm: "pada masa kini", en: "nowadays", bila: "untuk memperkenalkan isu semasa" },
      { bm: "sebenarnya", en: "actually", bila: "untuk menegaskan pendapat awak" },
      { bm: "akhir kata", en: "in closing", bila: "untuk menutup jawapan dengan kemas" },
    ],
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
