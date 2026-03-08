มี Table 3 tables โดยมีข้อมูลดังในไฟล์ csv ที่ส่งให้

1. Worker.csv - เก็บข้อมูลชื่อพนักงาน
   โดย column Salary คือเงินเดือนที่ได้ทั้งปี
2. Bonus.csv - เก็บข้อมูลโบนัสที่เคยให้พนักงาน
   (worker_ref_id จะเชื่อมกับ worker_id ของ table Worker)
3. Title.csv - เก็บข้อมูลตำแหน่งของพนักงานแต่ละคน
   (worker_ref_id จะเชื่อมกับ worker_id ของ table Worker)
   ถ้าคนไหนไม่มีตำแหน่งให้ตีเป็น Executive

A.ให้เขียน
SQL Query ในแต่ละข้อดังต่อไปนี้

1. แสดงเงินเดือนเฉลี่ยของแต่ละแผนก
2. แสดงจำนวนพนักงานในแต่ละแผนก
   โดยให้เรียงจากมากไปน้อย
3. แสดงพนักงานที่มีเงินเดือนเท่ากัน
4. แสดงแผนกที่มีการจ่ายโบนัสเยอะที่สุด
5. แสดงชื่อพนักงานที่เงินเดือนรวมกับโบนัสเยอะที่สุดในแต่ละแผนก
6. แสดงชื่อตำแหน่งที่เงินเดือนรวมกันเยอะที่สุดในแต่ละแผนก

B.ให้ออกแบบและสร้าง dashboard จากข้อมูลที่มีอยู่ เพื่อนำเสนอให้ผู้บริหาร
(ออกแบบเอง ว่าถ้าเป็นผู้บริหาร อยากเห็น dashboard แบบไหน)

Bonus:
สามารถนำเสนอ insights ของข้อมูลด้วยการ apply technique ต่างๆที่ต้องการได้

---

## 📋 โครงสร้างโปรเจกต์

```
app-sql/
├── worker.csv
├── bonus.csv
├── title.csv
├── database/
│   └── employees.db (SQLite database - ถ้าใช้ SQLite)
├── sql/
│   ├── queries.sql (SQL queries ทั้ง 6 ข้อ - สำหรับ SQLite)
│   └── queries_supabase.sql (SQL queries ทั้ง 6 ข้อ - สำหรับ Supabase/PostgreSQL)
├── src/
│   ├── database.py (setup SQLite database และ load data)
│   ├── database_supabase.py (setup Supabase database และ load data)
│   └── dashboard.py (Streamlit dashboard - รองรับทั้ง SQLite และ Supabase)
├── requirements.txt
├── env.example (ตัวอย่างไฟล์ environment variables สำหรับ Supabase)
└── README.md
```

## 🚀 การติดตั้งและใช้งาน

### 1. ติดตั้ง Dependencies

```bash
pip install -r requirements.txt
```

### 2. สร้าง Database และโหลดข้อมูล

#### วิธีที่ 1: ใช้ SQLite (Default)

```bash
python src/database.py
```

คำสั่งนี้จะ:
- สร้าง SQLite database ที่ `database/employees.db`
- สร้างตาราง Worker, Bonus, และ Title
- โหลดข้อมูลจากไฟล์ CSV
- เพิ่ม default title "Executive" สำหรับพนักงานที่ไม่มี title

#### วิธีที่ 2: ใช้ Supabase (แนะนำสำหรับ Production)

1. **สร้าง Supabase Project:**
   - ไปที่ https://supabase.com
   - สร้างโปรเจกต์ใหม่
   - เก็บ URL และ API Key

2. **สร้าง Tables ใน Supabase:**
   - ไปที่ SQL Editor ใน Supabase Dashboard
   - รัน SQL ต่อไปนี้:

```sql
CREATE TABLE "Worker" (
    "WORKER_ID" INTEGER PRIMARY KEY,
    "FIRST_NAME" TEXT NOT NULL,
    "LAST_NAME" TEXT NOT NULL,
    "SALARY" INTEGER NOT NULL,
    "JOINING_DATE" TIMESTAMP NOT NULL,
    "DEPARTMENT" TEXT NOT NULL
);

CREATE TABLE "Bonus" (
    "WORKER_REF_ID" INTEGER REFERENCES "Worker"("WORKER_ID"),
    "BONUS_AMOUNT" INTEGER NOT NULL,
    "BONUS_DATE" TIMESTAMP NOT NULL
);

CREATE TABLE "Title" (
    "WORKER_REF_ID" INTEGER REFERENCES "Worker"("WORKER_ID"),
    "WORKER_TITLE" TEXT NOT NULL,
    "AFFECTED_FROM" TIMESTAMP NOT NULL
);
```

3. **ตั้งค่า Environment Variables:**
   ```bash
   # สร้างไฟล์ .env จาก env.example
   cp env.example .env
   
   # แก้ไข .env และใส่ Supabase credentials
   SUPABASE_URL=https://your-project-id.supabase.co
   SUPABASE_KEY=your-supabase-anon-key
   ```

4. **โหลดข้อมูลไปยัง Supabase:**
   ```bash
   python src/database_supabase.py
   ```

**หมายเหตุ:** Dashboard จะตรวจสอบอัตโนมัติว่ามี Supabase credentials หรือไม่ ถ้ามีจะใช้ Supabase ถ้าไม่มีจะใช้ SQLite

### 3. ดู SQL Queries

ไฟล์ SQL queries มี 2 เวอร์ชัน:
- `sql/queries.sql` - สำหรับ SQLite
- `sql/queries_supabase.sql` - สำหรับ Supabase/PostgreSQL

ทั้งสองไฟล์ประกอบด้วย SQL queries ทั้ง 6 ข้อตามโจทย์:
1. แสดงเงินเดือนเฉลี่ยของแต่ละแผนก
2. แสดงจำนวนพนักงานในแต่ละแผนก (เรียงจากมากไปน้อย)
3. แสดงพนักงานที่มีเงินเดือนเท่ากัน
4. แสดงแผนกที่มีการจ่ายโบนัสเยอะที่สุด
5. แสดงชื่อพนักงานที่เงินเดือนรวมกับโบนัสเยอะที่สุดในแต่ละแผนก
6. แสดงชื่อตำแหน่งที่เงินเดือนรวมกันเยอะที่สุดในแต่ละแผนก

**ความแตกต่างระหว่าง SQLite และ PostgreSQL:**
- Query 3: SQLite ใช้ `GROUP_CONCAT()` แต่ PostgreSQL ใช้ `STRING_AGG()`
- Table names: PostgreSQL ต้องใช้ double quotes สำหรับ case-sensitive names

### 4. รัน Dashboard

```bash
streamlit run src/dashboard.py
```

Dashboard จะเปิดใน browser โดยอัตโนมัติ (ปกติที่ `http://localhost:8501`)

## 📊 Dashboard Features

### Main Metrics (KPI Cards)
- Total Employees
- Total Salary Budget
- Total Bonus Paid
- Average Salary
- Departments Count

### Tabs

1. **Department Overview**
   - Average salary by department (Bar chart)
   - Employee count by department (Bar chart)
   - Salary distribution by department (Pie chart)

2. **Compensation Analysis**
   - Total compensation (salary + bonus) by department
   - Top 5 employees by total compensation
   - Bonus payments over time (Line chart)
   - Detailed employee compensation table

3. **Position Analysis**
   - Total salary by position in each department
   - Position distribution (Pie chart)
   - Average salary by position

4. **Insights & Recommendations**
   - Salary distribution analysis (Histogram)
   - Cost per employee by department
   - Employees with same salary
   - Bonus analysis by department
   - Key findings และ recommendations

5. **SQL Queries Results** (NEW!)
   - แสดงผลลัพธ์จาก SQL queries ทั้ง 6 ข้อ
   - แสดง SQL code ของแต่ละ query
   - Visualization สำหรับแต่ละ query
   - รองรับทั้ง SQLite และ Supabase syntax

## 🔍 การใช้งาน SQL Queries

สามารถรัน SQL queries จากไฟล์ `sql/queries.sql` โดยใช้ SQLite command line หรือ tools อื่นๆ:

```bash
sqlite3 database/employees.db < sql/queries.sql
```

หรือใช้ Python:

```python
import sqlite3
import pandas as pd

conn = sqlite3.connect('database/employees.db')
df = pd.read_sql_query("SELECT * FROM Worker", conn)
print(df)
conn.close()
```

## 📝 หมายเหตุ

- **SQLite Mode:**
  - Database จะถูกสร้างใหม่ทุกครั้งที่รัน `database.py` (จะลบ database เดิมก่อน)
  - พนักงานที่ไม่มี title ใน Title table จะถูกตั้งค่าเป็น "Executive" อัตโนมัติ
  - Dashboard ใช้ caching เพื่อเพิ่มประสิทธิภาพในการโหลดข้อมูล

- **Supabase Mode:**
  - ข้อมูลจะ persist ใน Supabase cloud database
  - สามารถเข้าถึงได้จากหลายที่ผ่าน API
  - ต้องตั้งค่า environment variables (`SUPABASE_URL` และ `SUPABASE_KEY`)
  - Dashboard จะตรวจสอบอัตโนมัติว่ามี Supabase credentials หรือไม่

## 🔧 การเลือกใช้ Database

- **SQLite:** เหมาะสำหรับ development และ local testing
- **Supabase:** เหมาะสำหรับ production, sharing, และต้องการข้อมูล persist

Dashboard จะเลือกใช้ database อัตโนมัติตาม environment variables ที่มี
