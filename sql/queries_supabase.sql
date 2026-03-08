-- SQL Queries for Employee Analysis (Supabase/PostgreSQL)
-- Database: Supabase PostgreSQL

-- ============================================
-- Query 1: แสดงเงินเดือนเฉลี่ยของแต่ละแผนก (ต่อเดือน)
-- ============================================
SELECT 
    "DEPARTMENT",
    ROUND((AVG("SALARY") / 12.0)::numeric, 2) as AVG_SALARY
FROM "Worker"
GROUP BY "DEPARTMENT"
ORDER BY AVG_SALARY DESC;

-- ============================================
-- Query 2: แสดงจำนวนพนักงานในแต่ละแผนก
-- โดยให้เรียงจากมากไปน้อย
-- ============================================
SELECT 
    "DEPARTMENT",
    COUNT(*) as EMP_COUNT
FROM "Worker"
GROUP BY "DEPARTMENT"
ORDER BY EMP_COUNT DESC;

-- ============================================
-- Query 3: แสดงพนักงานที่มีเงินเดือนเท่ากัน
-- (ใช้ STRING_AGG แทน GROUP_CONCAT สำหรับ PostgreSQL)
-- ============================================
SELECT 
    "SALARY",
    STRING_AGG("FIRST_NAME" || ' ' || "LAST_NAME", ', ') as EMPLOYEES,
    COUNT(*) as COUNT
FROM "Worker"
GROUP BY "SALARY"
HAVING COUNT(*) > 1
ORDER BY "SALARY" DESC;

-- ============================================
-- Query 4: แสดงแผนกที่มีการจ่ายโบนัสเยอะที่สุด
-- ============================================
SELECT 
    w."DEPARTMENT",
    SUM(b."BONUS_AMOUNT") as TOTAL_BONUS
FROM "Worker" w
JOIN "Bonus" b ON w."WORKER_ID" = b."WORKER_REF_ID"
GROUP BY w."DEPARTMENT"
ORDER BY TOTAL_BONUS DESC;

-- ============================================
-- Query 5: แสดงชื่อพนักงานที่เงินเดือนรวมกับโบนัสเยอะที่สุดในแต่ละแผนก
-- ============================================
WITH TotalCompensation AS (
    SELECT 
        w."WORKER_ID",
        w."FIRST_NAME",
        w."LAST_NAME",
        w."DEPARTMENT",
        w."SALARY" + COALESCE(SUM(b."BONUS_AMOUNT"), 0) as TOTAL_COMP
    FROM "Worker" w
    LEFT JOIN "Bonus" b ON w."WORKER_ID" = b."WORKER_REF_ID"
    GROUP BY w."WORKER_ID", w."FIRST_NAME", w."LAST_NAME", w."DEPARTMENT", w."SALARY"
),
RankedEmployees AS (
    SELECT 
        *,
        ROW_NUMBER() OVER (PARTITION BY "DEPARTMENT" ORDER BY TOTAL_COMP DESC) as rn
    FROM TotalCompensation
)
SELECT 
    "DEPARTMENT",
    "FIRST_NAME" || ' ' || "LAST_NAME" as EMPLOYEE_NAME,
    TOTAL_COMP
FROM RankedEmployees
WHERE rn = 1
ORDER BY "DEPARTMENT";

-- ============================================
-- Query 6: แสดงชื่อตำแหน่งที่เงินเดือนรวมกันเยอะที่สุดในแต่ละแผนก
-- ============================================
WITH PositionSalary AS (
    SELECT 
        w."DEPARTMENT",
        COALESCE(t."WORKER_TITLE", 'Executive') as POSITION,
        SUM(w."SALARY") as TOTAL_SALARY
    FROM "Worker" w
    LEFT JOIN "Title" t ON w."WORKER_ID" = t."WORKER_REF_ID"
    GROUP BY w."DEPARTMENT", COALESCE(t."WORKER_TITLE", 'Executive')
),
RankedPositions AS (
    SELECT 
        *,
        ROW_NUMBER() OVER (PARTITION BY "DEPARTMENT" ORDER BY TOTAL_SALARY DESC) as rn
    FROM PositionSalary
)
SELECT 
    "DEPARTMENT",
    POSITION,
    TOTAL_SALARY
FROM RankedPositions
WHERE rn = 1
ORDER BY "DEPARTMENT";
