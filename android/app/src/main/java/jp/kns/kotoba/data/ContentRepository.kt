package jp.kns.kotoba.data

import android.database.sqlite.SQLiteDatabase
import java.io.File

/** 只读访问内容库。所有媒体路径相对 packDir。 */
class ContentRepository(private val packDir: File) {

    private val db: SQLiteDatabase = SQLiteDatabase.openDatabase(
        File(packDir, "content.db").absolutePath, null, SQLiteDatabase.OPEN_READONLY
    )

    fun words(): List<Item> = queryItems("kind='word' ORDER BY stage, item_id")
    fun wordsByUnit(unit: String): List<Item> = queryItems("kind='word' AND unit='$unit' ORDER BY item_id")
    fun sentences(): List<Item> = queryItems("kind='sentence' ORDER BY item_id")
    fun item(id: String): Item? = queryItems("item_id='$id'").firstOrNull()

    private fun queryItems(where: String): List<Item> {
        val out = ArrayList<Item>()
        db.rawQuery("SELECT item_id,kind,ja,reading,pos,stage,domain,audio_primary,image_primary FROM item WHERE $where", null).use { c ->
            while (c.moveToNext()) {
                out.add(Item(c.getString(0), c.getString(1), c.getString(2), c.getString(3),
                    c.getString(4), c.getInt(5), c.getString(6), c.getString(7) ?: "", c.getString(8) ?: ""))
            }
        }
        return out
    }

    /** 某 item 的图片媒体（main+alt）。 */
    fun images(itemId: String): List<MediaRef> = media(itemId, "image")
    fun audio(itemId: String, slow: Boolean = false): String? {
        val variant = if (slow) "slow" else "normal"
        db.rawQuery(
            "SELECT m.path FROM item_media im JOIN media m ON im.media_id=m.media_id " +
            "WHERE im.item_id=? AND m.type='audio' AND im.variant=? LIMIT 1",
            arrayOf(itemId, variant)
        ).use { c -> return if (c.moveToFirst()) c.getString(0) else null }
    }

    private fun media(itemId: String, type: String): List<MediaRef> {
        val out = ArrayList<MediaRef>()
        db.rawQuery(
            "SELECT m.media_id,m.type,m.path,m.variant FROM item_media im JOIN media m ON im.media_id=m.media_id " +
            "WHERE im.item_id=? AND m.type=? ORDER BY im.role", arrayOf(itemId, type)
        ).use { c ->
            while (c.moveToNext()) out.add(MediaRef(c.getString(0), c.getString(1), c.getString(2), c.getString(3)))
        }
        return out
    }

    fun scenes(): List<Scene> {
        val out = ArrayList<Scene>()
        db.rawQuery("SELECT scene_id,title_ja,place_id,stage FROM scene", null).use { c ->
            while (c.moveToNext()) out.add(Scene(c.getString(0), c.getString(1), c.getString(2), c.getInt(3)))
        }
        return out
    }

    fun related(itemId: String): List<String> {
        val out = ArrayList<String>()
        db.rawQuery("SELECT dst_id FROM relation WHERE src_id=? AND rel_type IN ('characteristic','uses','related')", arrayOf(itemId)).use { c ->
            while (c.moveToNext()) out.add(c.getString(0))
        }
        return out
    }

    fun file(rel: String): File = File(packDir, rel)
    fun close() = db.close()
}
