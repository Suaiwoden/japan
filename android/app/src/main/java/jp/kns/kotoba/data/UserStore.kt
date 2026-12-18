package jp.kns.kotoba.data

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper

/** 用户库：掌握度 / 证据 / 单元进度 / 复习调度。可写、可重置。 */
class UserStore(context: Context) : SQLiteOpenHelper(context, "user.db", null, 2) {

    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL(
            "CREATE TABLE mastery(item_id TEXT PRIMARY KEY, state INTEGER DEFAULT 0, " +
            "exposures INTEGER DEFAULT 0, correct INTEGER DEFAULT 0, wrong INTEGER DEFAULT 0, " +
            "due_at INTEGER DEFAULT 0, updated_at INTEGER)"
        )
        db.execSQL(
            "CREATE TABLE evidence(id INTEGER PRIMARY KEY AUTOINCREMENT, item_id TEXT, kind TEXT, " +
            "outcome INTEGER, created_at INTEGER)"
        )
        db.execSQL("CREATE TABLE unit_progress(unit_id TEXT PRIMARY KEY, status TEXT, updated_at INTEGER)")
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
        if (oldVersion < 2) db.execSQL("ALTER TABLE mastery ADD COLUMN due_at INTEGER DEFAULT 0")
    }

    /** 间隔重复（简化 FSRS）：按连续正确次数拉长间隔。 */
    private fun nextInterval(correctStreak: Int): Long {
        val days = when {
            correctStreak <= 1 -> 1
            correctStreak == 2 -> 2
            correctStreak == 3 -> 4
            correctStreak == 4 -> 7
            correctStreak == 5 -> 15
            else -> 30
        }
        return days * 24L * 3600L * 1000L
    }

    fun recordEvidence(itemId: String, kind: String, correct: Boolean) {
        val now = System.currentTimeMillis()
        writableDatabase.insert("evidence", null, ContentValues().apply {
            put("item_id", itemId); put("kind", kind); put("outcome", if (correct) 1 else 0); put("created_at", now)
        })
        val db = writableDatabase
        val prevCorrect = db.rawQuery("SELECT correct FROM mastery WHERE item_id=?", arrayOf(itemId)).use { c ->
            if (c.moveToFirst()) c.getInt(0) else 0
        }
        val streak = if (correct) prevCorrect + 1 else 0
        val state = if (correct) 3 else 1
        val due = if (correct) now + nextInterval(streak) else now + 3600L * 1000L
        db.execSQL(
            "INSERT INTO mastery(item_id,state,exposures,correct,wrong,due_at,updated_at) VALUES(?,?,?,?,?,?,?) " +
            "ON CONFLICT(item_id) DO UPDATE SET exposures=exposures+1, correct=?, wrong=?, state=MAX(state,?), due_at=?, updated_at=?",
            arrayOf(itemId, state.toString(), "1", if (correct) "1" else "0", if (correct) "0" else "1", due.toString(), now.toString(),
                streak.toString(), if (correct) "0" else "1", state.toString(), due.toString(), now.toString())
        )
    }

    fun masteryState(itemId: String): Int =
        readableDatabase.rawQuery("SELECT state FROM mastery WHERE item_id=?", arrayOf(itemId)).use { c ->
            if (c.moveToFirst()) c.getInt(0) else 0
        }

    fun learnedCount(): Int =
        readableDatabase.rawQuery("SELECT COUNT(*) FROM mastery WHERE state>=3", null).use { c ->
            if (c.moveToFirst()) c.getInt(0) else 0
        }

    /** 到期待复习的词条（state>=3 且 due_at<=now）。 */
    fun dueItems(now: Long = System.currentTimeMillis()): List<String> {
        val out = ArrayList<String>()
        readableDatabase.rawQuery(
            "SELECT item_id FROM mastery WHERE state>=3 AND due_at<=? ORDER BY due_at LIMIT 20",
            arrayOf(now.toString())
        ).use { c -> while (c.moveToNext()) out.add(c.getString(0)) }
        return out
    }

    fun dueCount(now: Long = System.currentTimeMillis()): Int =
        readableDatabase.rawQuery("SELECT COUNT(*) FROM mastery WHERE state>=3 AND due_at<=?", arrayOf(now.toString())).use { c ->
            if (c.moveToFirst()) c.getInt(0) else 0
        }

    fun setUnitDone(unitId: String) {
        writableDatabase.execSQL(
            "INSERT INTO unit_progress(unit_id,status,updated_at) VALUES(?,?,?) " +
            "ON CONFLICT(unit_id) DO UPDATE SET status='done', updated_at=?",
            arrayOf(unitId, "done", System.currentTimeMillis().toString(), System.currentTimeMillis().toString())
        )
    }

    fun isUnitDone(unitId: String): Boolean =
        readableDatabase.rawQuery("SELECT status FROM unit_progress WHERE unit_id=?", arrayOf(unitId)).use { c ->
            c.moveToFirst() && c.getString(0) == "done"
        }

    fun reset() {
        writableDatabase.execSQL("DELETE FROM mastery")
        writableDatabase.execSQL("DELETE FROM evidence")
        writableDatabase.execSQL("DELETE FROM unit_progress")
    }
}
