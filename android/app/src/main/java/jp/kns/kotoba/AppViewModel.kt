package jp.kns.kotoba

import android.app.Application
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import jp.kns.kotoba.audio.AudioPlayer
import jp.kns.kotoba.data.ContentRepository
import jp.kns.kotoba.data.LessonStep
import jp.kns.kotoba.data.UserStore
import jp.kns.kotoba.lesson.LessonEngine
import jp.kns.kotoba.pack.PackInstaller
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

enum class Screen { Loading, Home, Lesson, Lexicon, Settings, Result }

class AppViewModel(app: Application) : AndroidViewModel(app) {

    var screen by mutableStateOf(Screen.Loading)
    var error by mutableStateOf<String?>(null)

    lateinit var repo: ContentRepository
    lateinit var user: UserStore
    lateinit var player: AudioPlayer

    var steps by mutableStateOf<List<LessonStep>>(emptyList())
    var index by mutableStateOf(0)
    var answered by mutableStateOf<Boolean?>(null) // null=未答, true/false
    var slow by mutableStateOf(false)
    var score by mutableStateOf(0)
    var quizTotal by mutableStateOf(0)
    var learned by mutableStateOf(0)
    var unitDone by mutableStateOf(false)
    var currentUnit by mutableStateOf(LessonEngine.UNIT_KUDAMONO)
    var isReview by mutableStateOf(false)
    var dueCount by mutableStateOf(0)

    val step: LessonStep? get() = steps.getOrNull(index)

    init {
        viewModelScope.launch {
            try {
                val dir = withContext(Dispatchers.IO) { PackInstaller.install(getApplication()) }
                repo = ContentRepository(dir)
                user = UserStore(getApplication())
                player = AudioPlayer(getApplication())
                learned = user.learnedCount()
                unitDone = user.isUnitDone(LessonEngine.UNIT_KUDAMONO)
                dueCount = user.dueCount()
                screen = Screen.Home
            } catch (e: Exception) {
                error = e.message ?: "install failed"
            }
        }
    }

    fun startUnit(unit: String) {
        currentUnit = unit; isReview = false
        steps = LessonEngine.build(repo, unit)
        index = 0; answered = null; score = 0
        quizTotal = steps.count { it is LessonStep.Quiz }
        screen = Screen.Lesson
    }

    fun startReview() {
        val due = user.dueItems()
        if (due.isEmpty()) return
        isReview = true
        steps = LessonEngine.buildReview(repo, due)
        index = 0; answered = null; score = 0
        quizTotal = steps.count { it is LessonStep.Quiz }
        screen = Screen.Lesson
    }

    fun playCurrent() {
        val s = step ?: return
        val (id, _) = when (s) {
            is LessonStep.Contact -> s.item.itemId to false
            is LessonStep.Quiz -> s.q.promptItemId to s.q.isSentence
            else -> return
        }
        val path = repo.audio(id, slow) ?: repo.audio(id, false) ?: return
        player.play(repo.file(path), if (slow) 0.75f else 1.0f)
    }

    fun answer(optionItemId: String) {
        val s = step as? LessonStep.Quiz ?: return
        if (answered != null) return
        val correct = optionItemId == s.q.correctItemId
        answered = correct
        if (correct) score++
        user.recordEvidence(s.q.correctItemId, if (s.q.isSentence) "sentence_choose" else "listen_choose", correct)
        user.recordEvidence(s.q.promptItemId, "listen", correct)
    }

    fun next() {
        answered = null
        if (index < steps.size - 1) {
            index++
        } else {
            if (!isReview) user.setUnitDone(currentUnit)
            learned = user.learnedCount()
            dueCount = user.dueCount()
            unitDone = user.isUnitDone(LessonEngine.UNIT_KUDAMONO)
            screen = Screen.Result
        }
    }

    fun toggleSlow() { slow = !slow }
    fun goHome() { player.stop(); learned = user.learnedCount(); dueCount = user.dueCount(); screen = Screen.Home }
    fun openLexicon() { screen = Screen.Lexicon }
    fun openSettings() { screen = Screen.Settings }
    fun resetData() { user.reset(); learned = 0; unitDone = false }

    override fun onCleared() {
        if (::player.isInitialized) player.release()
        if (::repo.isInitialized) repo.close()
        super.onCleared()
    }
}
