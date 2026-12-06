--Removing serve attempts from 2021 and adding receive attempts
--ALTER TABLE "2021 Season Data" RENAME COLUMN 'Serve Attempts' to 'Receive Attempts';

--UPDATE "2021 Season Data"
--SET 'Receive Attempts' = "N/A";

--Join datasets 2021-2025 together
SELECT * FROM "2021 Season Data" 
UNION 
SELECT * FROM "2022 Season Data"
UNION 
SELECT * FROM "2023 Season Data"
UNION 
SELECT * FROM "2024 Season Data"
UNION 
SELECT * FROM "2025 Season Data";









