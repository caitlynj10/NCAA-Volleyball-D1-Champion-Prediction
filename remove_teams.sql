--Remove teams that haven't appeared in all 5 seasons
CREATE TABLE '2021_2025 RS Data' AS
SELECT * FROM 'All Season Data'
WHERE Team IN (
    SELECT Team 
    FROM 'All Season Data'
    GROUP BY Team
    HAVING COUNT(DISTINCT Season) = 5
)
ORDER BY Team, Season;


