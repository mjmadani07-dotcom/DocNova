# تطبیق، خروجی و تحویل

در پوشهٔ خصوصی اجرا، P همان work/planning است. همهٔ فرمان‌ها با پیشوند `python -m docnova` اجرا می‌شوند.

## reconcile RUN

در P/assembly، فایل front.md را با دو عنوان سطح دو «شناسنامه» و «پیش‌گفتار» و back.md را با «منابع و مآخذ»، «واژه‌نامه» و در صورت لزوم «پیوست‌ها» بسازید. شناسنامه از بندهای مستقل با برچسب پررنگ مانند `**عنوان:**` تشکیل می‌شود. نوع اثر، کد آموزشی، حرفه، مخاطب، سطح مهارت و ویرایش الزامی‌اند. نام پدیدآورندهٔ احرازشده فقط یک‌بار در شناسنامه می‌آید. برای هر فصل chapter-01-intro.md شامل هدف یادگیری، مقدمه و دانش‌ها و chapter-01-summary.md شامل جمع‌بندی فصل را با برچسب‌های پررنگ بسازید. موتور متن واحدهای بررسی‌شده را درج می‌کند. خروجی داخلی qa/working.md را بخوانید.

## assemble RUN

P/RECONCILIATION.json باید reviewer مستقل، findings خالی، candidate_sha256 از reconcile، edition_reason، contributors و دو نگاشت زیر را داشته باشد. در صورت اختلاف ویرایش، edition_resolution شامل input_sha256، recorded عین edition_text مبنا و resolved برابر ویرایش شناسنامه است.

- objects به ازای تک‌تک اشیای P/objects.json شامل sha256، reason، action و target است. برای retain یا merge یا redraw به tbl:ID یا fig:ID و برای integrate به عبارت عین متن ارجاع دهید. حذف غیرضروری با exclude نیازمند nonmaterial و verified درست است.
- units برای هر واحد شامل draft_sha256 آخرین تلاش، decision، technical_checked، privacy_checked، generalization_checked و applications است. برای هر شناسهٔ صنعتی عبارت واقعی و قابل تشخیص از متن واحد حاوی draft_quote بازبین را درج کنید. از عبارت ساده بدون نشانه‌گذاری استفاده کنید.

در صورت وجود پیش‌نویس، بازبین [موارد حذف‌شده](workgroup.md) را پیش از assemble تطبیق می‌دهد. در render متن شاهد هر بخش باید در همان واحد Word باقی مانده باشد.

## render RUN

برای ساخت فهرست‌ها به LibreOffice و امکان خروجی PDF با مقصدهای نام‌دار نیاز است. برای مطالب، جدول‌ها، شکل‌ها و پیوست‌های موجود، موتور فیلد قابل‌به‌روزرسانی TOC می‌سازد. نتیجهٔ نمایشی فهرست همراه با شماره‌صفحهٔ واقعی درون فیلد ذخیره می‌شود. متن دستی و فیلدهای شمارهٔ صفحه به‌تنهایی پذیرفته نمی‌شوند. پیش از فرمان، سه فایل با schema برابر 1 در P تهیه کنید. تصاویر را در output با مسیر نسبی قرار دهید. برای قواعد دقیق داده‌ها به global_check در docforge/quality23.py مراجعه کنید.

- REFERENCES-2.3.json با entries برای منابع علمی و notes برای پانویس‌ها شامل kind و برای منبع source_id، citation_label و locator.
- VISUAL-REGISTER-2.3.json با items شامل id، unit، mode، purpose، reason و برای تصاویر path، sha256، provenance، rights_status، rights_basis، attribution، technical_review و دادهٔ مبنای مربوط به نوع تصویر. تصمیم none دلیل می‌خواهد. جای خالی تصویر قابل تحویل نیست.
- GLOBAL-QA-2.3.json با reviewer مستقل، findings خالی، candidate_sha256، references_sha256، visuals_sha256 و checks شامل cross_chapter_coherence، scientific_review، repetition، answers، terminology، internal_references و visual_review. هر مورد pass و reason مبتنی بر بررسی واقعی می‌خواهد.

## paginate RUN و بررسی صفحات

qa/proof.docx و qa/proof.pdf برای بازبینی داخلی‌اند. انتساب صحیح فونت در فایل Word، به‌روزرسانی همهٔ فیلدها، صحت شماره صفحات، جای تصویر نسبت به توضیح، فهرست‌ها، خوانایی جدول، جهت و یکدستی پیوست را بررسی کنید. هیچ صفحه‌ای را از قلم نیندازید. در صورت نیاز به اصلاح، از منبع مربوط بازتولید کنید. فایل Word را دستی دستکاری نکنید.

qa/review.json باید reviewer، findings خالی، word_sha256 و pdf_sha256 از qa/pagination.json داشته باشد. در pages برای هر صفحه sha256، pass و observation مستقل و در index برای هر هدف label، actual، listed و index_page بر اساس مشاهدهٔ واقعی ثبت شود. در checks، وضعیت rights، position، readability، rtl، indexes، legal_and_scientific، edition و privacy لازم است. ایراد باز مانع تحویل است.

فونت فارسی B Lotus و فونت لاتین Times New Roman باید در فایل Word تنظیم شوند. نبود آن‌ها روی میزبان عامل مانع تولید و تحویل Word نیست. در این حالت رسید داخلی، صفحه‌بندی رندر را موقت گزارش می‌کند. پس از باز کردن فایل در Word با فونت‌های مقصد، فهرست‌ها را با Update entire table به‌روز و صفحه‌بندی را برای چاپ کنترل کنید. هیچ هشدار داخلی وارد متن فراگیر نشود.

## package RUN و archive RUN --commit SHA

خروجی handoff برای نظر متخصص است. خود Word و رسید مجاز را مطابق قرارداد مخزن خصوصی در نسخه‌ای تازه ثبت کنید. archive شناسهٔ کامل کامیت موجود در main و بایت‌های Word را کنترل می‌کند و نیازمند دسترسی خواندن Git است. نتیجه را با پیوند دقیق، هش، تعداد صفحه و وضعیت بازبینی اعلام کنید. اجازهٔ انتشار مستقل و مختص همان فایل است.
