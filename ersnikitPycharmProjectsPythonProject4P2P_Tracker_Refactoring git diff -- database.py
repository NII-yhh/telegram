[1mdiff --git a/database.py b/database.py[m
[1mindex 98dbda1..900d63a 100644[m
[1m--- a/database.py[m
[1m+++ b/database.py[m
[36m@@ -631,4 +631,20 @@[m [mdef get_admin_coin_stats():[m
         GROUP BY coin[m
         ORDER BY COUNT(*) DESC""")[m
         coins = cursor.fetchall()[m
[31m-        return coins[m
\ No newline at end of file[m
[32m+[m[32m        return coins[m
[32m+[m
[32m+[m[32mdef get_admin_active_users_stats():[m
[32m+[m[32m    with get_connection() as connection:[m
[32m+[m[32m        cursor = connection.cursor()[m
[32m+[m[32m        cursor.execute("""SELECT COUNT(*)[m
[32m+[m[32m        FROM users[m
[32m+[m[32m        WHERE last_active_at >= datetime('now', '-7 days')""")[m
[32m+[m[32m        active_7days = cursor.fetchone()[0][m
[32m+[m[32m        cursor.execute("""SELECT COUNT(*)[m
[32m+[m[32m        FROM users[m
[32m+[m[32m        WHERE last_active_at >= datetime('now', '-30 days')""")[m
[32m+[m[32m        active_30days = cursor.fetchone()[0][m
[32m+[m[32m        return {[m
[32m+[m[32m            "active_7days": active_7days,[m
[32m+[m[32m            "active_30days": active_30days,[m
[32m+[m[32m        }[m
