package jp.kns.kotoba.pack

import android.content.Context
import org.json.JSONObject
import java.io.File
import java.security.MessageDigest
import java.util.zip.ZipInputStream

/** 安装 core.knspack（MVP 从 assets；未来替换为下载器，接口不变）。 */
object PackInstaller {

    fun packDir(context: Context): File =
        File(context.filesDir, "packs/core/1.0.0")

    fun isInstalled(context: Context): Boolean {
        val d = packDir(context)
        return File(d, "manifest.json").exists() && File(d, "content.db").exists()
    }

    /** 返回安装目录；失败抛异常。校验每个文件 sha256，原子 rename。 */
    fun install(context: Context): File {
        val target = packDir(context)
        if (isInstalled(context)) return target

        val tmp = File(context.filesDir, "packs/.tmp-core-${System.currentTimeMillis()}")
        tmp.mkdirs()
        context.assets.open("core.knspack").use { input ->
            ZipInputStream(input.buffered()).use { zis ->
                var entry = zis.nextEntry
                while (entry != null) {
                    val out = File(tmp, entry.name)
                    if (entry.isDirectory) {
                        out.mkdirs()
                    } else {
                        out.parentFile?.mkdirs()
                        out.outputStream().use { zis.copyTo(it) }
                    }
                    zis.closeEntry()
                    entry = zis.nextEntry
                }
            }
        }

        // 校验 manifest
        val manifest = JSONObject(File(tmp, "manifest.json").readText())
        val files = manifest.getJSONArray("files")
        for (i in 0 until files.length()) {
            val f = files.getJSONObject(i)
            val path = f.getString("path")
            val expect = f.getString("sha256")
            val file = File(tmp, path)
            if (!file.exists()) throw IllegalStateException("missing: $path")
            if (sha256(file) != expect) throw IllegalStateException("checksum mismatch: $path")
        }

        target.parentFile?.mkdirs()
        if (target.exists()) target.deleteRecursively()
        if (!tmp.renameTo(target)) {
            tmp.copyRecursively(target, overwrite = true)
            tmp.deleteRecursively()
        }
        return target
    }

    private fun sha256(file: File): String {
        val md = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { ins ->
            val buf = ByteArray(65536)
            while (true) {
                val n = ins.read(buf)
                if (n <= 0) break
                md.update(buf, 0, n)
            }
        }
        return md.digest().joinToString("") { "%02x".format(it) }
    }
}
