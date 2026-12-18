package jp.kns.kotoba.lesson

import jp.kns.kotoba.data.ContentRepository
import jp.kns.kotoba.data.Item
import jp.kns.kotoba.data.LessonStep
import jp.kns.kotoba.data.QuizQuestion

/** 从内容库编排「くだもの」单元的学习序列。难度/新词控制在编排层，不交给 AI。 */
object LessonEngine {

    const val UNIT_ID = "s2.u03.kudamono"

    private val FRUITS = listOf(
        "ja.word.ringo", "ja.word.mikan", "ja.word.banana", "ja.word.ichigo",
        "ja.word.budou", "ja.word.momo", "ja.word.nashi", "ja.word.suika"
    )

    fun build(repo: ContentRepository): List<LessonStep> {
        val steps = ArrayList<LessonStep>()
        val fruits = FRUITS.mapNotNull { repo.item(it) }
        val scene = repo.scenes().firstOrNull { it.sceneId == "shop" } ?: repo.scenes().first()
        steps.add(LessonStep.Intro(scene))

        // 接触：逐词看图听音
        fruits.forEach { steps.add(LessonStep.Contact(it)) }

        // 听词选图（4 选 1）
        fruits.forEach { target ->
            val others = fruits.filter { it.itemId != target.itemId }.shuffled().take(3)
            val opts = (others + target).shuffled().map { it.itemId }
            steps.add(LessonStep.Quiz(QuizQuestion(target.itemId, target.ja, target.itemId, opts, false)))
        }

        // 听句选图：取含水果的句子
        val sentQuestions = repo.sentences().mapNotNull { s ->
            val fruit = FRUITS.firstOrNull { s.ja.contains(repo.item(it)?.ja ?: "@@") } ?: return@mapNotNull null
            val target = repo.item(fruit) ?: return@mapNotNull null
            val others = fruits.filter { it.itemId != target.itemId }.shuffled().take(3)
            val opts = (others + target).shuffled().map { it.itemId }
            LessonStep.Quiz(QuizQuestion(s.itemId, s.ja, target.itemId, opts, true))
        }.shuffled().take(6)
        steps.addAll(sentQuestions)

        steps.add(LessonStep.Done)
        return steps
    }
}
