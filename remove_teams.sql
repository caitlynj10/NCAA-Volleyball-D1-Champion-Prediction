--Remove teams that haven't appeared in all 5 seasons
SELECT * FROM '2021_2025'
WHERE Team IN (
    SELECT Team 
    FROM '2021_2025'
    GROUP BY Team
    HAVING COUNT(DISTINCT Season) = 5
)
ORDER BY Team, Season;

