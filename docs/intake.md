# آماده‌سازی یک کتابچه

مسیر P همان work/planning در پوشهٔ اجرای جاری است. هر مرحله را بعد از تهیهٔ شواهد اجرا کنید. الگوی دادهٔ ساختگی در tests/test_production.py فقط برای بررسی ساختار فایل‌هاست. مبنای محتوایی هر کتابچه دو فرم اصلی خودش است.

## standards RUN

عنوان، نقش، سطح، گام‌ها، دانش‌ها، مهارت‌ها، عملکرد و الزامات مشترک را از هر دو فرم استخراج و با متن و جداول آن‌ها مقابله کنید. در ریشهٔ اجرا plan.json و allocation.json را مطابق examples/harness/competency-training بسازید. هر الزام باید به واحد مناسب تخصیص یابد. questions.json نگاشتی از شناسهٔ هر واحد به پرسش مستقل آن است. در P/INDEPENDENT-ANALYSIS.md دامنه، ارجاع به بندهای هر دو فرم و تعارض‌ها را مستند کنید. مطالعهٔ پیش‌نویس و نسخهٔ مبنا را تا import به تعویق بیندازید.

در بازنگری، هارنس پس از تحلیل مستقل اثر انگشت هر الزام را با فهرست مبنا می‌سنجد. برای موارد تغییرکرده یا غایب به فرم اصلی برگردید. اگر اختلاف موجه است، در P/STANDARDS-CHECK.json بازبین مستقل reviewer، findings خالی و changes برای شناسه‌های اعلام‌شده ثبت کند. برای هر شناسه، disposition از reworded یا merged یا superseded یا out_of_scope، شواهد evidence، نشانی locator، دلیل reason و فهرست شناسه‌های جایگزین replacements لازم است. در صورت خطای استخراج، طرح را قبل از مهرشدن اصلاح کنید.

## kb0 RUN

ابتدا `shortlist RUN` و فقط هنگام نیاز `shortlist RUN --all` را ببینید. برای خواندن بخش مجاز از `source RUN KB-001 --permission "مبنای واقعی مجوز" --line 1` استفاده کنید. این فرمان پنجره‌ای از متن اصلی نشان می‌دهد. جدول، شکل، استثنا و موقعیت دقیق را در اصل سند بررسی کنید. عنوان و اعتبار را از روی نام فایل حدس نزنید.

در P/KB0-CONTEXT.json مقدار gaps باید آرایهٔ خالی باشد. selected نگاشت شناسه به title، edition، owner، scope، locator، permission_basis، excerpt عین متن، finding، limits و دو مقدار درست permitted و generalized_only است. دست‌کم یک مصداق واقعی و مجاز لازم است. در units برای هر شناسهٔ واحد، ids و application یا ids خالی و reason تعیین کنید. در excluded برای تک‌تک نامزدهای استفاده‌نشده دلیل بنویسید. برای بقیه، پس از ارزیابی تناسب نمایه، reuse_index را true و screening_basis را توضیح دهید یا دلایل مستقل ثبت کنید. هر منبع مفید خارج از فهرست هم قابل انتخاب است. موتور تصمیم همهٔ شناسه‌ها و خلاصهٔ عمومی را ذخیره می‌کند.

## pd0 RUN

پس از kb0، برای هر واحد از روی پرسش‌های مستقل در وب عمومی تحقیق کنید. منابع اولیه و ویرایش معتبر را بخوانید. جست‌وجو را با واژه‌های عمومی انجام دهید. برای هر شناسهٔ مستقل ID یادداشت مستند inputs/references/ID.md بسازید. در P/PRE-DRAFT-RESEARCH.json کلیدهای gaps آرایهٔ خالی، prior_exposure مقدار درست برای بازنگری و units نگاشت واحد به فهرست شواهد را ثبت کنید. هر شاهد شامل id، public_query، issuer، edition، locator، url ناشر با HTTPS، verified، applicability، evidence عین یادداشت، sha256 یادداشت و accessed_at با زمان واقعی ISO و منطقهٔ زمانی است. این مرحله مرور وب را به عامل محول می‌کند. اعتبار منبع و کاربرد قانونی نیازمند قضاوت تخصصی است.

## import RUN --draft "draft.docx"

پیش‌نویس کارگروه مبنای متن آموزشی است. نام فایل اصلی کارگروه را به import بدهید. فقط در صورت نبود پیش‌نویس گزینه را حذف کنید. نسخهٔ Word تولیدشده را برای مقایسه بخوانید. فرم‌ها دامنه و ارزشیابی را تعیین می‌کنند. ترتیب مطالعهٔ مستقل برای کنترل صحت است و به پژوهش اولویت تألیفی نمی‌دهد.

عامل پس از import و قبل از bind، [تطبیق پیش‌نویس](workgroup.md) را انجام می‌دهد. در P/DRAFT-AUDIT.md فقط نتیجهٔ مقایسه، محدودیت استخراج و تصمیم‌های مهم را بیاورید. در نبود پیش‌نویس، همین‌جا علت را ثبت کنید و از ساخت سابقهٔ فرضی بپرهیزید.

## bind RUN

- project.json در ریشهٔ اجرا شامل pack برابر competency-training، plan برابر plan.json، allocation برابر allocation.json، scopes، as_of، max_attempts و sources است. هر منبع path نسبی و meta شامل id، title، issuer، scope، kind و access دارد. برای ورودی مجاز external_allowed را با مبنای واقعی ثبت کنید. فرم‌ها technical_reference، پیش‌نویس draft و یادداشت‌های عمومی‌شدهٔ صنعتی case_data هستند. برای الزام حقوقی مشخصات اعتبار و دامنه لازم است.
- P/SOURCE-DISPOSITION.json شامل schema برابر 1 و files برای همهٔ ورودی‌ها با origin برابر project، path، decision از use یا exclude یا restricted، reason و در صورت استفاده source_id، codex_processing_authorized و authorization_basis است.
- P/RESEARCH-PLAN.json با schema برابر 1 و units شامل source_ids دقیق هر واحد، queries با یک تا شش عبارت، topics با حداقل سه موضوع متمایز، theory_word_target بین ۴۰۰ و ۵۰۰۰، visual و formula با required و reason است. در source_ids فقط منابع پشتیبان را بگذارید. نگاشت پیش‌نویس جداست. حداقل یک شاهد مستقل وب در هر واحد لازم است. برای هر منبع بررسی‌شده در pd0 که نیازی به استفاده از آن نیست در not_used همان واحد دلیل ثبت کنید. شناسه‌های صنعتی تخصیص‌یافته باید قابل ردیابی باشند.
- P/ADEQUACY-2.3.json با schema برابر 1 و units شامل source_diversity_reason، integration_plan، visual_ids و scope است. برای foundations، methods، equipment_tools، limitations و industrial_application مقدار applicable و reason بدهید. برای تصمیم مستدلِ بدون تصویر هم شناسه منظور کنید.
