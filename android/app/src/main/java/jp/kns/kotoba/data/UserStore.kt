package jp.kns.kotoba.data

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper

/** 用户库：掌握度 / 证据 / 单元进度。可写、可重置。 */
class UserStore(context: Context) : SQLiteOpenHelper(context, "user.db", null, 1) {

    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL(
            "CREATE TABLE mastery(item_id TEXT PRIMARY KEY, state INTEGER DEFAULT 0, " +
            "exposures INTEGER DEFAULT 0, correct INTEGER DEFAULT 0, wrong INTEGER DEFAULT 0, updated_at INTEGER)"
        )
        db.execSQL(
            "CREATE TABLE evidence(id INTEGER PRIMARY KEY AUTOINCREMENT, item_id TEXT, kind TEXT, " +
            "outcome INTEGER, created_at INTEGER)"
        )
        db.execSQL("CREATE TABLE unit_progress(unit_id TEXT PRIMARY KEY, status TEXT, updated_at INTEGER)")
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) { /* MVP v1 */ }

    fun recordEvidence(itemId: String, kind: String, correct: Boolean) {
        val now = System.currentTimeMillis()
        writableDatabase.insert("evidence", null, ContentValues().apply {
            put("item_id", itemId); put("kind", kind); put("outcome", if (correct) 1 else 0); put("created_at", now)
        })
        val db = writableDatabase
        db.execSQL(
            "INSERT INTO mastery(item_id,state,exposures,correct,wrong,updated_at) VALUES(?,?,?,?,?,?) " +
            "ON CONFLICT(item_id) DO UPDATE SET exposures=exposures+1, " +
            "correct=correct+?, wrong=wrong+?, updated_at=?",
            arrayOf(itemId, if (correct) 3 else 1, 1, if (correct) 1 else 0, if (correct) 0 else 1, now,
                if (correct) 1 else 0, if (correct) 0 else 1, now)
        )
    }

    fun masteryState(itemId: String): Int {
        readableDatabase.rawQuery("SELECT state FROM mastery WHERE item_id=?", arrayOf(itemId)).use { c ->
            return if (c.moveToFirst()) c.getInt(0) else 0
        }
    }

    fun learnedCount(): Int {
        readableDatabase.rawQuery("SELECT COUNT(*) FROM mastery WHERE state>=3", null).use { c ->
            return if (c.moveToFirst()) c.getInt(0) else 0
        }
    }

    fun setUnitDone(unitId: String) {
        writableDatabase.execSQL(
            "INSERT INTO unit_progress(unit_id,status,updated_at) VALUES(?,?,?) " +
            "ON CONFLICT(unit_id) DO UPDATE SET status='done', updated_at=?",
            arrayOf(unitId, "done", System.currentTimeMillis(), System.currentTimeMillis())
        )
    }

    fun isUnitDone(unitId: String): Boolean {
        readableDatabase.rawQuery("SELECT status FROM unit_progress WHERE unit_id=?", arrayOf(unitId)).use { c ->
            return c.moveToFirst() && c.getString(0) == "done"
        }
    }

    fun reset() {
        writableDatabase.execSQL("DELETE FROM mastery")
        writableDatabase.execSQL("DELETE FROM evidence")
        writableDatabase.execSQL("DELETE FROM unit_progress")
    }
}
