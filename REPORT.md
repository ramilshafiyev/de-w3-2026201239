# Həftə 3 — Data Anbarı və Analitik SQL Hesabatı

- **Tələbə:** Ramil Şəfiyev
- **Tələbə ID:** `2026201239`
- **Domen:** `onlayn_kurs` (`tələbə`, `kurs`, `qeydiyyat`)
- **Filiallar:** `Nəsimi`, `Səbail`, `Binəqədi`
- **Verilənlər bazası:** DuckDB + SQLAlchemy

---

## 1. Domenin Təhlili və Dənəvərlik
`onlayn_kurs` domeni tələbələrin müxtəlif kateqoriyalara (A, B, C, D) aid kurslara qeydiyyatdan keçməsi prosesini əhatə edir. Hər tələbə üç filialdan birinə (`Nəsimi`, `Səbail`, `Binəqədi`) və abunəlik planına (`standart` və ya `premium`) bağlıdır. Zamanla tələbələr filiallarını və ya planlarını dəyişə bilirlər ki, bu da tarixi analitikada nəzərə alınmalıdır.

**Fakt cədvəlinin dənəvərliyi:** `fact_registrations` cədvəlində hər bir sətir konkret bir tələbənin konkret bir tarixdə və filialda müəyyən bir kursa etdiyi tək bir qeydiyyat hadisəsini (`event_id`) təmsil edir.

---

## 2. Ulduz Sxemi (Star Schema)
Əl ilə çəkilmiş sxem `screenshots/star_schema.jpeg` faylında yerləşir. Eyni sxem kodla (Mermaid `erDiagram`):

```mermaid
erDiagram
    dim_student ||--o{ fact_registrations : "student_sk"
    dim_course ||--o{ fact_registrations : "course_sk"
    dim_branch ||--o{ fact_registrations : "branch_sk"
    dim_date ||--o{ fact_registrations : "date_key"

    fact_registrations {
        int event_id PK
        int student_sk FK
        int course_sk FK
        int branch_sk FK
        int date_key FK
        int quantity
        decimal unit_price
        decimal total_amount
    }
    dim_student {
        int student_sk PK
        int person_id
        string name
        string branch
        string plan
        date valid_from
        date valid_to
        boolean is_current
    }
    dim_course {
        int course_sk PK
        int item_id
        string title
        string category
        decimal price
    }
    dim_branch {
        int branch_sk PK
        string branch_name
    }
    dim_date {
        int date_key PK
        date full_date
        int year
        int quarter
        int month
        string month_name
        int day
        int day_of_week
    }
```

---

## 3. Yükləmə və Cədvəl Sətir Sayları
Yükləmə `src/load_warehouse.py` vasitəsilə SQLAlchemy parametrli sorğuları ilə icra olunub; `dim_date` cədvəli DuckDB `range()` funksiyası ilə tək `INSERT ... SELECT` sorğusunda doldurulub (`screenshots/02_load_warehouse.png`).

| Cədvəl | İlkin yükləmə | SCD 2 sonrası |
| :--- | :---: | :---: |
| `dim_date` | 332 | 332 |
| `dim_branch` | 3 | 3 |
| `dim_course` | 300 | 300 |
| `dim_student` | 800 | 840 |
| `fact_registrations` | 25,000 | 25,000 |

---

## 4. SCD Type 2 Tətbiqi (`src/apply_scd2.py`)
`onlayn_kurs_changes_2026201239.csv` faylındakı 49 dəyişiklik emal edildi: 40 yeni versiya yaradıldı, 9 sətirdə atributlar dəyişmədiyi üçün yeni versiya açılmadı (`screenshots/03_scd2_applied.png`).

**Ən çox dəyişiklik olan tələbə (`queries/00_scd2_top_person.sql`):** `person_id = 5` (`tələbə_5`)

| student_sk | person_id | name | branch | plan | valid_from | valid_to | is_current |
| :---: | :---: | :--- | :--- | :--- | :---: | :---: | :---: |
| 5 | 5 | tələbə_5 | Binəqədi | premium | 2026-01-01 | 2026-08-31 | False |
| 801 | 5 | tələbə_5 | Səbail | standart | 2026-09-01 | 9999-12-31 | True |

---

## 5. Analitik Sorğular

### 5a. Filial üzrə aylıq hadisə sayı və gəlir (`queries/01_monthly_branch_revenue.sql`)
Cəmi 33 sətir (`screenshots/04_queries_abc.png`). İlk sətirlər:

| year | month | branch_name | event_count | total_revenue |
| :---: | :---: | :--- | :---: | :---: |
| 2026 | 1 | Binəqədi | 731 | 38,636.12 |
| 2026 | 1 | Nəsimi | 775 | 42,107.06 |
| 2026 | 1 | Səbail | 749 | 38,862.72 |
| 2026 | 2 | Binəqədi | 706 | 35,662.74 |

### 5b. Hər ayın top-3 kursu (`queries/02_top3_courses_per_month.sql`)
**Seçim əsaslandırması:** `DENSE_RANK()` seçildi, çünki eyni gəlirə malik kurslar olduqda növbəti sıranın atlanmasının qarşısını alır. Filtrləmə üçün alt sorğu əvəzinə DuckDB `QUALIFY` istifadə edildi. İlk sətirlər (2026, Yanvar):

| year | month | rnk | title | category | reg_count | total_revenue |
| :---: | :---: | :---: | :--- | :---: | :---: | :---: |
| 2026 | 1 | 1 | kurs_211 | D | 14 | 1,663.64 |
| 2026 | 1 | 2 | kurs_137 | C | 14 | 1,548.30 |
| 2026 | 1 | 3 | kurs_44 | B | 12 | 1,238.40 |

### 5c. Filial üzrə aylıq gəlir artım faizi (`queries/03_monthly_branch_growth.sql`)
`LAG()` funksiyası ilə hesablandı (`screenshots/04_queries_abc.png`). İlk sətirlər (`Binəqədi`):

| branch_name | year | month | revenue | prev_revenue | growth_pct |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Binəqədi | 2026 | 1 | 38,636.12 | NULL | NULL |
| Binəqədi | 2026 | 2 | 35,662.74 | 38,636.12 | -7.70% |
| Binəqədi | 2026 | 3 | 40,281.82 | 35,662.74 | +12.95% |
| Binəqədi | 2026 | 4 | 39,327.30 | 40,281.82 | -2.37% |

### 5d. Heç vaxt istifadə olunmamış kurslar (`queries/04_unused_courses.sql`)
`LEFT JOIN ... WHERE f.event_id IS NULL` anti-join sorğusu **0 sətir** qaytardı (`screenshots/05_queries_de.png`) — 25,000 qeydiyyat ərzində mövcud 300 kursun hamısına ən azı bir dəfə qeydiyyat edilib.

### 5e. SCD 2 vs SCD 1 filial üzrə gəlir müqayisəsi (`queries/05_scd2_vs_scd1_revenue.sql`)
`screenshots/05_queries_de.png`:

| branch_name | scd2_revenue | scd1_revenue | diff (SCD2 - SCD1) |
| :--- | :---: | :---: | :---: |
| Binəqədi | 436,695.82 | 437,470.95 | -775.13 |
| Nəsimi | 423,186.04 | 420,117.46 | +3,068.58 |
| Səbail | 442,010.13 | 444,303.58 | -2,293.45 |

**SCD 1 və SCD 2 niyə fərqli rəqəm verir və hansı rəhbər üçün hansı düzgündür?**
Tələbələr il ərzində filial dəyişdikdə SCD 2 keçmiş qeydiyyatları hadisə baş verən andakı filiala, SCD 1 isə tələbənin cari filialına aid edir (ümumi gəlir dəyişmir, fərqlərin cəmi `0.00`-dır). **Maliyyə direktoru və filial rəhbərləri** üçün tarixi KPI və bonus hesablamasında **SCD 2** düzgündür; **marketinq və CRM rəhbəri** üçün isə mövcud aktiv müştəri portfelinin ümumi dəyərini (LTV) görmək baxımından **SCD 1** faydalıdır.

### 5f. İndeksdən əvvəl və sonra `EXPLAIN ANALYZE` (`queries/06_explain_analyze.sql`)
`src/task5f_explain.py` nəticəsi (`screenshots/06_explain_analyze.png`):
- **İndeksdən əvvəl:** Python ölçümü `26.54 ms` (DuckDB `Total Time: 0.0110s`)
- **İndeksdən sonra (`idx_fact_student_sk`, `idx_student_person_curr`):** Python ölçümü `17.53 ms` (DuckDB `Total Time: 0.0122s`)
- **Müşahidə:** DuckDB sütun əsaslı (columnar) və vektorlaşdırılmış mühərrik olduğundan 25,000 sətirlik analitik aqreqasiyada ardıcıl skan (hash join) artıq ~11–12 ms ərzində bitir; indekslər əsasən nöqtəvi axtarışlarda (OLTP) üstünlük verir.

---

## 6. SQL Injection Nümayişi (`src/task6_sql_injection.py`)
Lokal bazada aparılan testdə (`screenshots/07_sql_injection.png`) `' OR '1'='1` girişi:
- **Sətir birləşdirmə (zəif):** `WHERE branch_name = '' OR '1'='1'` şəklində icra olunaraq bütün 3 filialı (`Binəqədi`, `Nəsimi`, `Səbail`) qaytardı.
- **Parametrli sorğu (təhlükəsiz):** Giriş SQL kodu deyil, mətn parametri kimi qəbul edildiyindən sorğu bloklandı və `[]` qaytardı.

---

## 7. Sınanan "Maraqlı Məsləhətlər"
1. **Mermaid `erDiagram`:** Sxemi kod kimi saxlamaq versiya nəzarətini (Git diff) və komanda ilə paylaşımı asanlaşdırır.
2. **DuckDB `range()` ilə `dim_date`:** Python dövrü yazmadan bütün tarix ölçüsünü tək `INSERT ... SELECT` sorğusu ilə daha sürətli və təmiz yaratmaq mümkündür.
3. **DuckDB `QUALIFY`:** Pəncərə funksiyalarının (`DENSE_RANK`) nəticəsini əlavə alt sorğu (subquery/CTE) yazmadan birbaşa filtrləyərək SQL kodunu qısaldır.
