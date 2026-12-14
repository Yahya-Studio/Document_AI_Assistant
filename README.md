<div dir="rtl">

<p align="center">
  <strong>العربية (الرئيسية)</strong> | <strong><a href="README_en.md">English</a></strong>
</p>

<h1 align="center">Document AI Assistant — المساعد الذكي للمستندات (RAG)</h1>

<p align="center">
  تطبيق ويب ذكي متكامل يعتمد على تقنية <strong>الاسترجاع المعزز بالتوليد (Retrieval-Augmented Generation - RAG)</strong> يتيح للمستخدمين رفع مستنداتهم باللغتين العربية والإنجليزية، وفهرستها محلياً في قاعدة متجهات دائمة، والتفاعل معها عبر واجهة محادثة حديثة للحصول على إجابات دقيقة وموثقة بالمصادر وأرقام الصفحات.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/uv-Package_Manager-DE5FE9?style=for-the-badge&logo=uv&logoColor=white" alt="uv" />
  <img src="https://img.shields.io/badge/FastAPI-0.168-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/LangChain-1.6-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white" alt="LangChain" />
  <img src="https://img.shields.io/badge/ChromaDB-Vector_Store-FF6B35?style=for-the-badge&logo=databricks&logoColor=white" alt="ChromaDB" />
  <img src="https://img.shields.io/badge/Google_Gemini-API-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Google Gemini" />
  <img src="https://img.shields.io/badge/Pydantic-v2-E92063?style=for-the-badge&logo=pydantic&logoColor=white" alt="Pydantic" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white" alt="Tailwind CSS" />
  <img src="https://img.shields.io/badge/JavaScript-ES2023-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black" alt="JavaScript" />
  <img src="https://img.shields.io/badge/Pytest-9-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white" alt="Pytest" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="MIT License" />
</p>

---

## جدول المحتويات

- [نبذة عن المشروع والمميزات الرئيسية](#نبذة-عن-المشروع-والمميزات-الرئيسية)
- [التقنيات المستخدمة](#التقنيات-المستخدمة)
- [معمارية النظام ومخطط انتقال البيانات](#معمارية-النظام-ومخطط-انتقال-البيانات)
- [هيكلة المشروع](#هيكلة-المشروع)
- [المتطلبات المسبقة](#المتطلبات-المسبقة)
- [التثبيت والإعداد من الصفر](#التثبيت-والإعداد-من-الصفر)
- [أنواع الملفات المدعومة وطريقة الاستخدام](#أنواع-الملفات-المدعومة-وطريقة-الاستخدام)
- [مكونات RAG والميزات المتقدمة](#مكونات-rag-والميزات-المتقدمة)
- [الأمان وحماية البيانات](#الأمان-وحماية-البيانات)
- [الاختبارات والتحقق](#الاختبارات-والتحقق)
- [المشكلات المعروفة والقيود الحالية](#المشكلات-المعروفة-والقيود-الحالية)
- [أفكار التطوير المستقبلية](#أفكار-التطوير-المستقبلية)
- [المساهمة](#المساهمة)
- [الرخصة](#الرخصة)

---

## نبذة عن المشروع والمميزات الرئيسية

يهدف **Document AI Assistant** إلى تحويل المستندات والملفات الثابتة إلى قاعدة معرفية محلية قابلة للاستعلام باللغة الطبيعية دون الحاجة لتشغيل أي نماذج لغوية محلية تستهلك موارد الجهاز. تتم عمليات استخراج النصوص، وتنظيفها، وتقسيمها، وتخزين المتجهات (`ChromaDB`)، وتشغيل خادم الويب والواجهة محلياً بالكامل، بينما تعتمد عمليات التضمين الرقمي (`Embeddings`) وتوليد الإجابات على واجهات **Google Gemini API** السحابية.

### المميزات الأساسية

- **دعم ثنائي اللغة متكامل (العربية والإنجليزية):**
  - اللغة العربية هي اللغة الافتراضية مع دعم **RTL** كامل في الواجهة العربية و**LTR** في الواجهة الإنجليزية.
  - نظام ترجمة مركزي منظم (`localization/ar.json` و`localization/en.json`) دون نصوص مبعثرة.
  - دعم طرح الأسئلة بالعربية أو الإنجليزية (حتى الأسئلة العربية التي تتضمن مصطلحات تقنية إنجليزية) والإجابة بلغة السؤال نفسه، مع ضبط اتجاه الفقرات والقوائم الإنجليزية تلقائياً داخل العرض العربي.
- **تصميم ويب حديث ومتجاوب مع الوضع الفاتح والداكن:**
  - واجهة ويب سريعة مبنية بـ **HTML5 + Tailwind CSS 4 + JavaScript** دون أي مكتبات واجهة ثقيلة أو انتظار شبكة خارجية.
  - تبديل فوري بين الوضع الفاتح (**Light Mode**) والوضع الداكن (**Dark Mode**) مع حفظ تفضيل اللغة والمظهر محلياً.
- **معالجة ذكية لأنواع متعددة من المستندات:**
  - دعم `.pdf` و`.docx` و`.txt` و`.md` و`.html` مع استخراج أرقام الصفحات في PDF وقراءة العناوين والفقرات والجداول بالترتيب في Word.
  - اكتشاف ملفات PDF الممسوحة ضوئياً (المحتوية على صور دون طبقة نصية) وتنبيه المستخدم بأنها تحتاج إلى **OCR** دون الادعاء بفهرستها.
  - منع تكرار فهرسة الملف نفسه عبر بصمة `SHA-256` مع إتاحة إعادة المعالجة بضغطة زر وتعديل `Chunk Size` و`Chunk Overlap`.
- **توليد موثق ومقيد بالمصادر:**
  - توجيه صارم للنموذج بالاعتماد الحصري على المقاطع المسترجعة، ومنع الاختلاق، والتصريح عند نقص المعلومات.
  - عرض المصادر المعتمدة مع اسم الملف، ورقم الصفحة إن وجد، ودرجة الصلة، ومقتطف النص.
  - فصل سجل المحادثة عن قاعدة المتجهات بحيث يمسح زر «محادثة جديدة» رسائل الجلسة فقط دون المساس بالمستندات المفهرسة.
- **ميزات RAG متقدمة وقابلة للتوسع:**
  - البحث الدلالي (**Semantic Search**)، والبحث بالكلمات المفتاحية (**BM25**)، والبحث الهجين (**Hybrid Search - RRF**).
  - إعادة ترتيب النتائج (**Reranking**) لتحسين دقة المقاطع الأولى.
  - وحدة تقييم مدمجة لحساب **Context Precision** و**Context Recall** و**Faithfulness**.

---

## التقنيات المستخدمة

| الطبقة | التقنيات والمكتبات | الوظيفة الأساسية |
| --- | --- | --- |
| **بيئة التشغيل والإدارة** | Python 3.12+، `uv` (`pyproject.toml` + `uv.lock`) | عزل البيئة وإدارة الاعتماديات عبر الأنظمة |
| **خادم الويب والـ API** | FastAPI، Uvicorn، Pydantic v2، `python-multipart` | تقديم الواجهة ونقاط REST API والتحقق من البيانات |
| **تنسيق RAG** | LangChain، `langchain-core`، `langchain-text-splitters` | بناء السلاسل وتقسيم النصوص وإدارة المسترجعات |
| **النماذج السحابية** | `google-genai`، `langchain-google-genai` | التضمين (`gemini-embedding-001`) والتوليد (`gemini-3.5-flash-lite`) |
| **قاعدة المتجهات** | ChromaDB، `langchain-chroma` | التخزين المحلي الدائم للمتجهات والبحث الدلالي |
| **قراءة المستندات** | PyMuPDF، `python-docx`، BeautifulSoup4، `lxml` | استخراج نصوص PDF وWord وHTML والترميزات العربية |
| **البحث الهجين والمرونة** | `rank-bm25`، `tenacity` | البحث بالكلمات المفتاحية وإعادة المحاولة عند حدود المعدل |
| **واجهة المستخدم** | HTML5، Tailwind CSS 4، JavaScript | واجهة تفاعلية تدعم RTL/LTR وLight/Dark Mode |
| **الإعدادات والاختبارات** | `pydantic-settings`، `python-dotenv`، Pytest | إدارة المتغيرات السرية واختبار جميع الطبقات |

---

## معمارية النظام ومخطط انتقال البيانات

يعمل النظام عبر مسارين منفصلين يربط بينهما المنسق `RAGPipeline` في `core/pipeline.py`:

1. **مسار الفهرسة (`Ingestion Pipeline`):** يستقبل الملفات، ويتحقق من الامتداد والحجم والتوقيع الثنائي وبصمة `SHA-256` لمنع التكرار، ثم يستخرج النصوص والبيانات الوصفية (أو يكتشف الحاجة إلى OCR)، وينظف النصوص، ويقسمها إلى مقاطع (`Chunks`)، ثم يرسلها إلى **Google Gemini Embeddings API** ويخزن المتجهات بشكل دائم في **ChromaDB**.
2. **مسار الاسترجاع والتوليد (`Query & Evaluation Pipeline`):** يحدد لغة السؤال (عربي/إنجليزي)، ويسترجع المقاطع الأكثر صلة عبر البحث الدلالي أو BM25 أو الهجين (RRF) مع إعادة الترتيب الاختيارية، ثم يولّد إجابة منظمة وموجزة عبر **Google Gemini API** مع إرفاق المصادر وأرقام الصفحات أو حساب مؤشرات التقييم.

<div align="center">

```mermaid
flowchart TB
    subgraph Ingestion["مسار معالجة وفهرسة المستندات (Ingestion Pipeline)"]
        direction LR
        U1["المستخدم<br/>(رفع PDF / DOCX / TXT / MD / HTML)"] --> VAL["التحقق من الملف<br/>الامتداد + الحجم + التوقيع + SHA-256"]
        VAL -->|"ملف مكرر بنفس الإعدادات"| SKIP["تخطي الفهرسة<br/>وإرجاع السجل المحفوظ"]
        VAL -->|"ملف جديد أو إعادة معالجة"| LOAD["قارئات المستندات<br/>(PyMuPDF / python-docx / BS4)"]
        LOAD -->|"PDF صور بدون نص"| OCR["تسجيل الحالة: يحتاج إلى OCR<br/>وتنبيه المستخدم"]
        LOAD -->|"نص مستخرج + رقم الصفحة"| CLEAN["تنظيف النص وتقسيمه<br/>(NFKC + Chunk Size & Overlap + Metadata)"]
        CLEAN --> EMB["Google Gemini Embeddings API<br/>(gemini-embedding-001 · 3072 dim)"]
        EMB --> DB[("ChromaDB Persistent Storage<br/>data/chroma_db/ + registry.json")]
    end

    subgraph Query["مسار الاسترجاع والتوليد والتقييم (RAG Query Pipeline)"]
        direction LR
        Q1["سؤال المستخدم<br/>(عربي / إنجليزي / مختلط)"] --> LANG["كشف لغة السؤال<br/>(Arabic / English)"]
        LANG --> RET["طبقة الاسترجاع<br/>(Semantic / BM25 / Hybrid RRF)"]
        DB --> RET
        RET -->|"تفعيل إعادة الترتيب"| RERANK["Relevance Reranker<br/>(دمج التشابه وتغطية المصطلحات)"]
        RET -->|"دون إعادة ترتيب"| GEN
        RERANK --> GEN["Google Gemini API<br/>(Prompt مقيد بالمصادر + تلخيص واضح)"]
        GEN -->|"توفر السياق"| ANS["الإجابة بلغة السؤال<br/>+ المصادر وأرقام الصفحات"]
        GEN -->|"نقص المعلومات"| REF["التصريح بعدم كفاية المعلومات"]
        ANS --> UI["واجهة الويب + وحدة التقييم<br/>(Precision / Recall / Faithfulness)"]
    end
```

</div>

---

## هيكلة المشروع

```text
Document_AI_Assistant/
├── LICENSE                       # رخصة MIT (Yahya-Studio)
├── README.md                     # التوثيق الرئيسي باللغة العربية
├── README_en.md                  # التوثيق الثانوي المطابق باللغة الإنجليزية
├── pyproject.toml                # تعريف المشروع والاعتماديات عبر UV
├── uv.lock                       # قفل الإصدارات لضمان التطابق عبر البيئات
├── .env.example                  # قالب متغيرات البيئة (بدون مفاتيح حقيقية)
├── .gitignore                    # استثناء .env و .venv وبيانات data/ المحلية
├── app.py                        # خادم FastAPI ونقاط REST API وتشغيل الواجهة
│
├── frontend/                     # واجهة الويب الحديثة
│   ├── index.html                # هيكل الصفحة والتبويبات مع دعم الوصول والـ RTL/LTR
│   ├── tailwind.css              # حزمة Tailwind CSS 4 المحلية (دون انتظار CDN)
│   ├── styles.css                # الألوان والتمرير وتنسيق Markdown ثنائي الاتجاه
│   └── app.js                    # منطق التفاعلات والرفع والمحادثة والمظهر والترجمة
│
├── config/
│   └── settings.py               # الإعدادات المركزية والتحقق منها عبر Pydantic
├── core/
│   ├── models.py                 # نماذج البيانات (DocumentRecord, RAGResponse, Citations)
│   ├── exceptions.py             # الاستثناءات النطاقية المعرّفة بـ error_code
│   └── pipeline.py               # المنسق الرئيسي لخطي الفهرسة والاسترجاع (RAGPipeline)
├── loaders/                      # قارئات الملفات: PDF, DOCX, TXT, MD, HTML + المصنع
├── processing/                   # تنظيف النصوص (cleaner.py) وتقسيمها (chunker.py)
├── embeddings/                   # خدمة التضمين عبر Gemini مع Retry ومعالجة الأخطاء
├── vectorstore/                  # تغليف ChromaDB الدائم (chroma_store.py) وسجل الملفات (registry.py)
├── retrieval/                    # البحث الدلالي، BM25، البحث الهجين (RRF)، وإعادة الترتيب
├── generation/                   # قوالب Prompts المقيدة بالمصادر ومولّد Gemini
├── evaluation/                   # حساب مؤشرات Context Precision و Context Recall و Faithfulness
├── localization/                 # الترجمة المركزية (ar.json, en.json, i18n.py)
├── utils/                        # التجزئة، التحقق من الملفات، كشف اللغة، التفضيلات، والتسجيل الآمن
├── data/                         # التخزين المحلي الدائم (ChromaDB، السجل، التفضيلات، النسخ)
└── tests/                        # اختبارات Pytest الشاملة لجميع الطبقات والواجهة
```

---

## المتطلبات المسبقة

يعمل المشروع على **Windows** و**macOS** و**Linux** دون أي متطلبات خاصة بنظام واحد:

- **Python 3.12+** (تم الاختبار على Python 3.13)
- **[uv](https://docs.astral.sh/uv/)** لإدارة البيئة الافتراضية وتثبيت الاعتماديات تلقائياً
- مفتاح **Google Gemini API Key** صالح من [Google AI Studio](https://aistudio.google.com/)
- اتصال بالإنترنت للتواصل مع واجهات **Google Gemini API**

---

## التثبيت والإعداد من الصفر

### 1. تثبيت أداة `uv` (في حال عدم توفرها)

**على Linux و macOS:**

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**على Windows (PowerShell):**

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. استنساخ المشروع وتثبيت الاعتماديات

```bash
git clone https://github.com/Yahya-Studio/Document_AI_Assistant.git
cd Document_AI_Assistant
uv sync
```

> يقوم أمر `uv sync` بإنشاء بيئة `.venv` مستقلة داخل مجلد المشروع وتثبيت نسخة Python المتوافقة وكافة المكتبات المحددة في `uv.lock` دون التأثير على حزم النظام.

### 3. الحصول على Gemini API Key وإعداد ملف `.env`

1. افتح [Google AI Studio](https://aistudio.google.com/) وأنشئ مفتاح API جديداً.
2. انسخ ملف القالب `.env.example` إلى `.env`:

**على Linux و macOS:**

```bash
cp .env.example .env
```

**على Windows (PowerShell / CMD):**

```powershell
copy .env.example .env
```

3. افتح ملف `.env` وضع مفتاحك الفعلي في `GEMINI_API_KEY`:

```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_CHAT_MODEL=gemini-3.5-flash-lite
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
GEMINI_TEMPERATURE=0.2

CHROMA_PERSIST_DIR=data/chroma_db
CHROMA_COLLECTION_NAME=documents

CHUNK_SIZE=1000
CHUNK_OVERLAP=200
MAX_FILE_SIZE_MB=25

RETRIEVAL_TOP_K=4
SEARCH_MODE=semantic
ENABLE_RERANKING=false

DEFAULT_LANGUAGE=ar
DEFAULT_THEME=light
```

### 4. تشغيل التطبيق

```bash
uv run python app.py
```

أو عبر Uvicorn مباشرة أثناء التطوير مع إعادة التحميل التلقائي:

```bash
uv run uvicorn app:app --host 127.0.0.1 --port 8000 --reload
```

بعد التشغيل، افتح المتصفح على الرابط:

```text
http://127.0.0.1:8000
```

---

## أنواع الملفات المدعومة وطريقة الاستخدام

### الصيغ المدعومة

1. **PDF (`.pdf`)**: استخراج النصوص صفحةً بصفحة مع أرقام الصفحات والترتيب المنطقي للنص العربي، واكتشاف ملفات PDF الممسوحة ضوئياً التي تحتاج إلى OCR.
2. **Microsoft Word (`.docx`)**: قراءة العناوين والفقرات والجداول بترتيب ظهورها الفعلي داخل المستند.
3. **Plain Text (`.txt`)**: قراءة النصوص مع دعم `UTF-8` و`UTF-16` وترميزات العربية (`cp1256` و`iso-8859-6`).
4. **Markdown (`.md`)**: استخراج محتوى الملفات النصية المنظمة.
5. **HTML (`.html`)**: استخراج النصوص والجداول وتنظيف وسوم `<script>` و`<style>`.

### خطوات الاستخدام

1. افتح تبويب **إدارة المستندات** واسحب ملفاً أو عدة ملفات ثم اضغط **رفع ومعالجة الملفات**.
2. تابع حالة كل ملف (`جاهز` / `يحتاج إلى OCR` / `فشل`)، ويمكنك **إعادة المعالجة** بعد تعديل حجم المقطع أو **حذف** أي مستند لإزالة متجهاته من قاعدة البيانات نهائياً.
3. انتقل إلى تبويب **المحادثة** واكتب سؤالك بالعربية أو الإنجليزية (مع إمكانية تصفية البحث على مستند محدد).
4. افتح قسم **المصادر** أسفل كل إجابة لمعاينة اسم الملف ورقم الصفحة ودرجة الصلة ومقتطف النص.
5. استخدم زر **محادثة جديدة** في القائمة الجانبية لبدء جلسة جديدة دون التأثير على المستندات المفهرسة.

---

## مكونات RAG والميزات المتقدمة

- **التضمينات (`embeddings/gemini_embeddings.py`):** يستخدم نموذج `gemini-embedding-001` مع تخصيص `RETRIEVAL_DOCUMENT` عند الفهرسة و`RETRIEVAL_QUERY` عند البحث، وإرسال المقاطع على دفعات مع آلية إعادة المحاولة (`tenacity`).
- **قاعدة البيانات المتجهية (`vectorstore/chroma_store.py`):** تخزين محلي دائم في `data/chroma_db/` باستخدام مقياس جيب التمام (`cosine`)، مع الاحتفاظ بالبيانات بعد إغلاق التطبيق وإعادة تشغيله.
- **طرق الاسترجاع (`retrieval/`):**
  - **Semantic Search:** البحث الدلالي عبر المتجهات في ChromaDB.
  - **Keyword Search (`BM25`):** بحث بالكلمات المفتاحية مع تطبيع محرفي آمن للعربية أثناء البحث فقط.
  - **Hybrid Search (`RRF`):** دمج نتائج البحث الدلالي وBM25 عبر خوارزمية Reciprocal Rank Fusion لجمع دقة المصطلحات مع الفهم الدلالي.
  - **Reranking:** إعادة ترتيب المقاطع المسترجعة بمزج درجة الاسترجاع مع تغطية مصطلحات السؤال والعبارات المطابقة.
- **التوليد (`generation/gemini_generator.py`):** توليد إجابات منظمة وموجزة عبر Google Gemini API مع الالتزام الصارم بالمحتوى المسترجع وذكر المصادر.
- **تقييم الجودة (`evaluation/metrics.py`):**
  - **Context Precision:** دقة وترتيب المقاطع المسترجعة.
  - **Faithfulness:** مدى استناد الإجابة إلى المقاطع المسترجعة دون اختلاق.
  - **Context Recall:** نسبة تغطية الحقائق المرجعية (يتطلب إدخال إجابة مرجعية **Ground Truth**، ويوضح النظام ذلك صراحةً عند عدم توفرها).

---

## الأمان وحماية البيانات

- حفظ مفاتيح API داخل `.env` فقط وعدم تضمينها في الكود أو المستودع (`.env` مستبعد في `.gitignore`).
- حجب المفاتيح والرموز السرية تلقائياً من السجلات ورسائل الأخطاء عبر `SecretRedactionFilter` و`redact_secrets`.
- التحقق الصارم من الامتداد، والحد الأقصى لحجم الملف، والتوقيع الثنائي للملفات المرفوعة (`%PDF-`، `PK`، ومنع الملفات الثنائية المقنعة كنصوص).
- بناء مخرجات المحادثة في الواجهة عبر `textContent` وعقد DOM آمنة دون `innerHTML` لمنع هجمات **XSS**.

---

## الاختبارات والتحقق

لتشغيل جميع اختبارات الوحدات والتكامل وواجهات الويب عبر `uv`:

```bash
uv run pytest
```

تغطي الاختبارات (`30` اختباراً) إعدادات المشروع والأمان، وقراءة الأنواع الخمسة واكتشاف OCR، وتنظيف النصوص وتقسيمها، والتخزين الدائم والحذف في ChromaDB، ومنع التكرار وإعادة المعالجة، والبحث الهجين وBM25 وReranking، ومؤشرات التقييم، والترجمة المركزية، وتقديم الواجهة ونقاط FastAPI.

---

## المشكلات المعروفة والقيود الحالية

- **ملفات PDF الممسوحة ضوئياً (Scanned PDFs):** يكتشف النظام الملفات المصورة وينبّه المستخدم إلى أنها تحتاج إلى OCR دون معالجتها بـ OCR محلياً (للحفاظ على خفة استهلاك موارد الجهاز).
- **مؤشر Context Recall:** يعتمد قياسه على توفير إجابة مرجعية (`Ground Truth`) من المستخدم أو مجموعة اختبار معدة مسبقاً.
- **تأثير الشبكة السحابية:** يعتمد زمن الاستجابة في التضمين والتوليد على جودة الاتصال بالإنترنت وحدود معدل الطلبات في Google Gemini API.

---

## أفكار التطوير المستقبلية

- دعم استخراج النصوص من ملفات PDF المصورة (OCR) اختيارياً عبر واجهات الرؤية السحابية.
- حفظ سجل المحادثات المتعدد في قاعدة بيانات خفيفة محلية (`SQLite`) لاستعادة الجلسات السابقة.
- إضافة تقييم دفعي (`Batch Evaluation`) لملفات أسئلة وإجابات مرجعية مع تصدير النتائج بصيغ `JSON` و`CSV`.
- دعم اختيار أكثر من مستند محدد معاً في فلتر المحادثة.

---

## المساهمة

نرحب بمساهماتكم لتطوير المشروع:

1. قم بعمل Fork للمستودع.
2. أنشئ فرعاً جديداً للميزة (`git checkout -b feature/amazing-feature`).
3. نفّذ تعديلاتك وتأكد من نجاح الاختبارات (`uv run pytest`).
4. اعتمد التغييرات (`git commit -m "Add amazing feature"`).
5. ادفع الفرع (`git push origin feature/amazing-feature`) وافتح Pull Request.

---

## الرخصة

هذا المشروع مرخص بموجب رخصة **MIT** — حقوق النشر © 2026 **[Yahya-Studio](https://github.com/Yahya-Studio)**. راجع ملف [LICENSE](LICENSE) للتفاصيل.

</div>
