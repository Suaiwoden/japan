package jp.kns.kotoba.data

data class Item(
    val itemId: String,
    val kind: String,
    val ja: String,
    val reading: String,
    val pos: String,
    val stage: Int,
    val domain: String,
    val audioPrimary: String,
    val imagePrimary: String,
)

data class MediaRef(val mediaId: String, val type: String, val path: String, val variant: String)

data class Scene(val sceneId: String, val titleJa: String, val placeId: String, val stage: Int)

/** 一道理解检测题：听词/句，从图片选项中选正确答案。 */
data class QuizQuestion(
    val promptItemId: String,   // 播放的音频所属 item
    val promptJa: String,
    val correctItemId: String,  // 正确图片所属 item
    val optionItemIds: List<String>, // 含正确项，乱序
    val isSentence: Boolean,
)

sealed class LessonStep {
    data class Intro(val scene: Scene) : LessonStep()
    data class Contact(val item: Item) : LessonStep()
    data class Quiz(val q: QuizQuestion) : LessonStep()
    data object Done : LessonStep()
}
