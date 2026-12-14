# Qərar Jurnalı (DECISIONS.md) — Tələbə ID: 2026201239

## Qərar 1: Fakt cədvəlinin dənəvərliyi (Granularity)
- **Seçim:** Hər bir sətir fərdi qeydiyyat hadisəsini (`event_id`) təmsil edir (`fact_registrations`).
- **Rədd edilən alternativ:** Günlük və ya aylıq filial üzrə aqreqasiya olunmuş (cəmlənmiş) fakt cədvəli.
- **Səbəb:** Atomar dənəvərlik istənilən ölçü üzrə yenidən qruplaşdırmağa, SCD Type 2 tarixçəsini dəqiq bağlamağa və anti-join kimi detal sorğuları itkisiz icra etməyə imkan verir.

## Qərar 2: Surroqat açarların (Surrogate Keys) istifadəsi
- **Seçim:** Bütün ölçülərdə (`student_sk`, `course_sk`, `branch_sk`, `date_key`) süni tam ədədli surroqat açarlar əsas açar (PK) kimi seçildi; təbii açarlar (`person_id`, `item_id`) adi sütun kimi saxlanıldı.
- **Rədd edilən alternativ:** `person_id` və `item_id` təbii açarlarının birbaşa fakt cədvəlinə xarici açar (FK) kimi bağlanması.
- **Səbəb:** SCD Type 2 zamanı eyni `person_id` bir neçə fərqli versiya sətirinə malik olur; təbii açar unikal qala bilmədiyi üçün tarixi versiyaları fərqləndirmək yalnız surroqat açarla (`student_sk`) mümkündür.

## Qərar 3: Tələbə ölçüsü üçün SCD Tipi
- **Seçim:** `dim_student` cədvəlində `branch` və `plan` dəyişiklikləri üçün **SCD Type 2** (`valid_from`, `valid_to`, `is_current`) tətbiq edildi.
- **Rədd edilən alternativ:** **SCD Type 1** (köhnə dəyərin üzərinə yazmaq) və ya **SCD Type 3** (yalnız əvvəlki dəyər üçün əlavə sütun).
- **Səbəb:** SCD 1 tarixi filial məlumatını silir və keçmiş maliyyə hesabatlarını təhrif edir; SCD 3 isə ikidən artıq dəyişikliyi saxlaya bilmir. SCD 2 bütün dəyişiklik tarixçəsini tam qoruyur.
