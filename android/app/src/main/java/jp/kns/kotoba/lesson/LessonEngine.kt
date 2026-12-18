package jp.kns.kotoba.lesson

import jp.kns.kotoba.data.ContentRepository
import jp.kns.kotoba.data.LessonStep
import jp.kns.kotoba.data.QuizQuestion

/** 从内容库编排学习序列。难度/新词控制在编排层，不交给 AI。支持多单元 + 复习。 */
object LessonEngine {

    const val UNIT_KUDAMONO = "kudamono"
    const val UNIT_OTO = "oto"

    private val FRUITS = listOf(
        "ja.word.ringo", "ja.word.mikan", "ja.word.banana", "ja.word.ichigo",
        "ja.word.budou", "ja.word.momo", "ja.word.nashi", "ja.word.suika"
    )
    private val VOWELS = listOf("ja.kana.a", "ja.kana.i", "ja.kana.u", "ja.kana.e", "ja.kana.o")

    fun unitTitle(unit: String): String = when (unit) {
        UNIT_OTO -> "おと"
        else -> "くだもの"
    }

    fun build(repo: ContentRepository, unit: String): List<LessonStep> = when (unit) {
        UNIT_OTO -> buildOto(repo)
        else -> buildKudamono(repo)
    }

    private fun buildKudamono(repo: ContentRepository): List<LessonStep> {
        val steps = ArrayList<LessonStep>()
        val fruits = FRUITS.mapNotNull { repo.item(it) }
        val scene = repo.scenes().firstOrNull { it.sceneId == "shop" } ?: repo.scenes().first()
        steps.add(LessonStep.Intro(scene))
        fruits.forEach { steps.add(LessonStep.Contact(it)) }
        fruits.forEach { target ->
            val others = fruits.filter { it.itemId != target.itemId }.shuffled().take(3)
            steps.add(LessonStep.Quiz(QuizQuestion(target.itemId, target.ja, target.itemId, (others + target).shuffled().map { it.itemId }, false)))
        }
        val sentQ = repo.sentences().mapNotNull { s ->
            val fruit = FRUITS.firstOrNull { s.ja.contains(repo.item(it)?.ja ?: "@@") } ?: return@mapNotNull null
            val target = repo.item(fruit) ?: return@mapNotNull null
            val others = fruits.filter { it.itemId != target.itemId }.shuffled().take(3)
            LessonStep.Quiz(QuizQuestion(s.itemId, s.ja, target.itemId, (others + target).shuffled().map { it.itemId }, true))
        }.shuffled().take(6)
        steps.addAll(sentQ)
        steps.add(LessonStep.Done)
        return steps
    }

    private fun buildOto(repo: ContentRepository): List<LessonStep> {
        val steps = ArrayList<LessonStep>()
        val vowels = VOWELS.mapNotNull { repo.item(it) }
        vowels.forEach { steps.add(LessonStep.Contact(it)) }
        vowels.forEach { target ->
            val others = vowels.filter { it.itemId != target.itemId }
            steps.add(LessonStep.Quiz(QuizQuestion(target.itemId, target.ja, target.itemId, (others + target).shuffled().map { it.itemId }, false)))
        }
        steps.add(LessonStep.Done)
        return steps
    }

    /** 复习：对到期词条做听音选图。选项取自同单元词池。 */
    fun buildReview(repo: ContentRepository, dueIds: List<String>): List<LessonStep> {
        val steps = ArrayList<LessonStep>()
        val allWords = repo.words()
        dueIds.forEach { id ->
            val target = repo.item(id) ?: return@forEach
            val pool = allWords.filter { it.itemId != id && it.imagePrimary.isNotEmpty() }
            val others = pool.shuffled().take(3)
            if (others.size < 3) return@forEach
            steps.add(LessonStep.Quiz(QuizQuestion(id, target.ja, id, (others + target).shuffled().map { it.itemId }, false)))
        }
        steps.add(LessonStep.Done)
        return steps
    }
}
