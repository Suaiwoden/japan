package jp.kns.kotoba.audio

import android.content.Context
import androidx.media3.common.MediaItem
import androidx.media3.common.PlaybackParameters
import androidx.media3.exoplayer.ExoPlayer
import java.io.File

/** 本地音频播放（Media3）。支持慢速/常速、重听。 */
class AudioPlayer(context: Context) {
    private val player = ExoPlayer.Builder(context).build()

    fun play(file: File, speed: Float = 1.0f) {
        player.stop()
        player.setMediaItem(MediaItem.fromUri(file.toURI().toString()))
        player.playbackParameters = PlaybackParameters(speed)
        player.prepare()
        player.playWhenReady = true
    }

    fun setSpeed(speed: Float) {
        player.playbackParameters = PlaybackParameters(speed)
    }

    fun stop() = player.stop()
    fun release() = player.release()
}
