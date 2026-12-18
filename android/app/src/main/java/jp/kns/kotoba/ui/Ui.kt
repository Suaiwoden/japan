package jp.kns.kotoba.ui

import android.graphics.BitmapFactory
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import jp.kns.kotoba.AppViewModel
import jp.kns.kotoba.Screen
import jp.kns.kotoba.data.ContentRepository
import jp.kns.kotoba.data.LessonStep
import jp.kns.kotoba.lesson.LessonEngine
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

private val Leaf = Color(0xFF6B8E5A)
private val Paper = Color(0xFFFAF6EE)
private val Ink = Color(0xFF3A3A32)
private val Soft = Color(0xFF7A7A6C)

@Composable
fun PackImage(repo: ContentRepository, rel: String?, modifier: Modifier = Modifier) {
    if (rel.isNullOrEmpty()) { Box(modifier.background(Color(0xFFE8E2D4))); return }
    var bmp by remember(rel) { mutableStateOf<androidx.compose.ui.graphics.ImageBitmap?>(null) }
    LaunchedEffect(rel) {
        bmp = withContext(Dispatchers.IO) {
            runCatching { BitmapFactory.decodeFile(repo.file(rel).absolutePath)?.asImageBitmap() }.getOrNull()
        }
    }
    val b = bmp
    if (b != null) Image(bitmap = b, contentDescription = null, modifier = modifier, contentScale = ContentScale.Fit)
    else Box(modifier.background(Color(0xFFE8E2D4)))
}

@Composable
fun Root(vm: AppViewModel) {
    MaterialTheme(colorScheme = lightColorScheme(primary = Leaf, background = Paper, surface = Paper)) {
        Surface(modifier = Modifier.fillMaxSize(), color = Paper) {
            when (vm.screen) {
                Screen.Loading -> Center("よみこみ中…")
                Screen.Home -> Home(vm)
                Screen.Lesson -> Lesson(vm)
                Screen.Lexicon -> Lexicon(vm)
                Screen.Settings -> Settings(vm)
                Screen.Result -> Result(vm)
            }
            vm.error?.let { Center("エラー: $it") }
        }
    }
}

@Composable
private fun Center(text: String) {
    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { Text(text, color = Ink, fontSize = 18.sp) }
}

@Composable
private fun TopBar(title: String, onBack: (() -> Unit)? = null) {
    Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
        if (onBack != null) Text("←", fontSize = 24.sp, color = Leaf, modifier = Modifier.clickable { onBack() }.padding(end = 12.dp))
        Text(title, fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Ink)
    }
}

@Composable
private fun Home(vm: AppViewModel) {
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(24.dp)) {
        Text("ことばの世界", fontSize = 30.sp, fontWeight = FontWeight.Bold, color = Ink)
        Text("おとと えで せかいを しろう", fontSize = 14.sp, color = Soft, modifier = Modifier.padding(top = 4.dp))
        Spacer(Modifier.height(24.dp))
        UnitCard("くだもの", "えを 見て きく", vm.unitDone) { vm.startUnit("kudamono") }
        Spacer(Modifier.height(12.dp))
        UnitCard("おと", "あ い う え お", vm.user.isUnitDone("oto")) { vm.startUnit("oto") }
        Spacer(Modifier.height(12.dp))
        Card(colors = CardDefaults.cardColors(containerColor = Color.White), modifier = Modifier.fillMaxWidth()) {
            Column(Modifier.padding(20.dp)) {
                Text("ふくしゅう", fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Ink)
                Text(if (vm.dueCount > 0) "いま ${vm.dueCount} こ" else "いま は ないよ", fontSize = 14.sp, color = Soft)
                Spacer(Modifier.height(12.dp))
                Button(onClick = { vm.startReview() }, enabled = vm.dueCount > 0, colors = ButtonDefaults.buttonColors(containerColor = Leaf)) { Text("ふくしゅうする") }
            }
        }
        Spacer(Modifier.height(16.dp))
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            OutlinedButton(onClick = { vm.openLexicon() }, modifier = Modifier.weight(1f)) { Text("ずかん") }
            OutlinedButton(onClick = { vm.openSettings() }, modifier = Modifier.weight(1f)) { Text("せってい") }
        }
        Spacer(Modifier.height(24.dp))
        Text("まなんだ ことば: ${vm.learned}", fontSize = 14.sp, color = Soft)
    }
}

@Composable
private fun UnitCard(title: String, sub: String, done: Boolean, onStart: () -> Unit) {
    Card(colors = CardDefaults.cardColors(containerColor = Color.White), modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.padding(20.dp)) {
            Text(title, fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Ink)
            Text(sub, fontSize = 14.sp, color = Soft)
            Spacer(Modifier.height(12.dp))
            Button(onClick = onStart, colors = ButtonDefaults.buttonColors(containerColor = Leaf)) { Text(if (done) "もういちど" else "はじめる") }
        }
    }
}

@Composable
private fun Lesson(vm: AppViewModel) {
    val step = vm.step ?: return
    Column(Modifier.fillMaxSize().padding(20.dp)) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Text("←", fontSize = 24.sp, color = Leaf, modifier = Modifier.clickable { vm.goHome() }.padding(end = 12.dp))
            Text(if (vm.isReview) "ふくしゅう" else LessonEngine.unitTitle(vm.currentUnit), fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Ink, modifier = Modifier.weight(1f))
            Text("${vm.index + 1}/${vm.steps.size}", fontSize = 14.sp, color = Soft)
        }
        Spacer(Modifier.height(12.dp))
        when (step) {
            is LessonStep.Intro -> {
                Text(step.scene.titleJa, fontSize = 26.sp, fontWeight = FontWeight.Bold, color = Ink)
                Text("えを 見て、おとを きいて", fontSize = 15.sp, color = Soft, modifier = Modifier.padding(top = 8.dp))
                Spacer(Modifier.weight(1f))
                Button(onClick = { vm.next() }, modifier = Modifier.fillMaxWidth(), colors = ButtonDefaults.buttonColors(containerColor = Leaf)) { Text("はじめる") }
            }
            is LessonStep.Contact -> {
                LaunchedEffect(vm.index) { vm.playCurrent() }
                PackImage(vm.repo, step.item.imagePrimary, Modifier.fillMaxWidth().height(260.dp).clip(RoundedCornerShape(16.dp)))
                Spacer(Modifier.height(16.dp))
                Text(step.item.ja, fontSize = 34.sp, fontWeight = FontWeight.Bold, color = Ink, modifier = Modifier.align(Alignment.CenterHorizontally))
                Row(Modifier.fillMaxWidth().padding(top = 12.dp), horizontalArrangement = Arrangement.Center) {
                    OutlinedButton(onClick = { vm.playCurrent() }) { Text("🔊 きく") }
                    Spacer(Modifier.width(12.dp))
                    OutlinedButton(onClick = { vm.toggleSlow() }) { Text(if (vm.slow) "ゆっくり ✓" else "ゆっくり") }
                }
                Spacer(Modifier.weight(1f))
                Button(onClick = { vm.next() }, modifier = Modifier.fillMaxWidth(), colors = ButtonDefaults.buttonColors(containerColor = Leaf)) { Text("つぎへ") }
            }
            is LessonStep.Quiz -> {
                LaunchedEffect(vm.index) { vm.playCurrent() }
                Text(if (step.q.isSentence) "きいて、えを えらぼう" else "きいて、えを えらぼう", fontSize = 16.sp, color = Soft)
                Row(Modifier.padding(top = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                    OutlinedButton(onClick = { vm.playCurrent() }) { Text("🔊 もういちど") }
                    Spacer(Modifier.width(12.dp))
                    Text(step.q.promptJa, fontSize = 18.sp, color = Ink)
                }
                Spacer(Modifier.height(16.dp))
                val opts = step.q.optionItemIds
                Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    for (row in opts.chunked(2)) {
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            for (id in row) {
                                val item = vm.repo.item(id)
                                val isCorrect = id == step.q.correctItemId
                                val border = when {
                                    vm.answered == null -> Color.Transparent
                                    isCorrect -> Leaf
                                    else -> Color(0xFFD8D2C4)
                                }
                                Card(
                                    modifier = Modifier.weight(1f).clickable { vm.answer(id) },
                                    colors = CardDefaults.cardColors(containerColor = Color.White),
                                    border = androidx.compose.foundation.BorderStroke(3.dp, border)
                                ) {
                                    PackImage(vm.repo, item?.imagePrimary, Modifier.fillMaxWidth().height(140.dp).padding(8.dp))
                                }
                            }
                        }
                    }
                }
                Spacer(Modifier.height(16.dp))
                when (vm.answered) {
                    true -> Text("⭕ せいかい！", fontSize = 22.sp, color = Leaf, fontWeight = FontWeight.Bold)
                    false -> Text("❌ おしい！もういちど きいて", fontSize = 18.sp, color = Color(0xFFB06A3A))
                    null -> Text("えを タップして こたえて", fontSize = 14.sp, color = Soft)
                }
                Spacer(Modifier.weight(1f))
                if (vm.answered != null) {
                    Button(onClick = { vm.next() }, modifier = Modifier.fillMaxWidth(), colors = ButtonDefaults.buttonColors(containerColor = Leaf)) { Text("つぎへ") }
                }
            }
            LessonStep.Done -> LaunchedEffect(Unit) { vm.next() }
        }
    }
}

@Composable
private fun Lexicon(vm: AppViewModel) {
    Column(Modifier.fillMaxSize().padding(20.dp)) {
        TopBar("ずかん") { vm.goHome() }
        Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            for (item in vm.repo.words()) {
                Card(colors = CardDefaults.cardColors(containerColor = Color.White), modifier = Modifier.fillMaxWidth().clickable {
                    val p = vm.repo.audio(item.itemId, false) ?: return@clickable
                    vm.player.play(vm.repo.file(p))
                }) {
                    Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                        PackImage(vm.repo, item.imagePrimary, Modifier.size(72.dp).clip(RoundedCornerShape(12.dp)))
                        Spacer(Modifier.width(16.dp))
                        Column {
                            Text(item.ja, fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Ink)
                            Text("🔊 タップで きく", fontSize = 12.sp, color = Soft)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun Settings(vm: AppViewModel) {
    Column(Modifier.fillMaxSize().padding(20.dp)) {
        TopBar("せってい") { vm.goHome() }
        Text("がくしゅうデータを リセット", fontSize = 16.sp, color = Ink)
        Spacer(Modifier.height(8.dp))
        OutlinedButton(onClick = { vm.resetData() }) { Text("リセットする") }
        Spacer(Modifier.height(24.dp))
        Text("この画面のみ中国語表示が可能です。", fontSize = 12.sp, color = Soft)
        Text("学习界面保持日语沉浸；设置/调试可用中文。", fontSize = 12.sp, color = Soft)
        Spacer(Modifier.height(16.dp))
        Text("MVP 构建链验证版 · 音频/图片为占位素材", fontSize = 12.sp, color = Soft)
    }
}

@Composable
private fun Result(vm: AppViewModel) {
    Column(Modifier.fillMaxSize().padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
        Text("🎉", fontSize = 56.sp)
        Text("よくできました！", fontSize = 28.sp, fontWeight = FontWeight.Bold, color = Ink, modifier = Modifier.padding(top = 12.dp))
        Text("せいかい ${vm.score} / ${vm.quizTotal}", fontSize = 18.sp, color = Soft, modifier = Modifier.padding(top = 8.dp))
        Text("まなんだ ことば: ${vm.learned}", fontSize = 14.sp, color = Soft, modifier = Modifier.padding(top = 4.dp))
        Spacer(Modifier.height(32.dp))
        Button(onClick = { vm.goHome() }, colors = ButtonDefaults.buttonColors(containerColor = Leaf)) { Text("ホームへ") }
    }
}
