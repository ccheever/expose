package dev.exact.bench

import android.content.Context
import android.util.JsonReader

// The heavy list's data (~/bench/heavybench/SPEC.md, data/messages.json), shared by the Views and
// Compose apps so both pay the same parse. Parsed with the platform's streaming JsonReader.

const val PLAIN = 0
const val BOLD = 1
const val ITALIC = 2
const val CODE = 3
const val LINK = 4
const val MENTION = 5
const val TAG = 6

class Run(val t: String, val s: Int)
class Photo(val src: String, val w: Int, val h: Int)
class Link(val thumb: String, val title: String, val description: String, val site: String)
class Quote(val author: String, val excerpt: String)
class Reaction(val emoji: String, val count: Int)

class Message(
    val id: String,
    val index: Int,
    val author: String,
    val avatar: String,
    val minutesAgo: Double,
    val paragraphs: List<List<Run>>,
    val photos: List<Photo>,
    val link: Link?,
    val quote: Quote?,
    val reactions: List<Reaction>,
) {
    fun withReactions(r: List<Reaction>) =
        Message(id, index, author, avatar, minutesAgo, paragraphs, photos, link, quote, r)

    fun asLive(k: Int) =
        Message("live-$k", -k, author, avatar, 0.0, paragraphs, photos, link, quote, reactions)
}

/** "3m ago" / "2h ago" / "4d ago". */
fun ago(minutes: Double): String = when {
    minutes < 60 -> "${minutes.toInt()}m ago"
    minutes < 1440 -> "${(minutes / 60).toInt()}h ago"
    else -> "${(minutes / 1440).toInt()}d ago"
}

object Feed {
    fun load(context: Context): List<Message> {
        val out = ArrayList<Message>(10_000)
        context.assets.open("messages.json").bufferedReader().use { input ->
            val r = JsonReader(input)
            r.beginObject()
            while (r.hasNext()) {
                if (r.nextName() == "messages") {
                    r.beginArray()
                    while (r.hasNext()) out.add(message(r))
                    r.endArray()
                } else r.skipValue()
            }
            r.endObject()
        }
        return out
    }

    private fun style(s: String) = when (s) {
        "bold" -> BOLD; "italic" -> ITALIC; "code" -> CODE; "link" -> LINK
        "mention" -> MENTION; "tag" -> TAG; else -> PLAIN
    }

    private fun message(r: JsonReader): Message {
        var id = ""; var index = 0; var author = ""; var avatar = ""; var minutes = 0.0
        val paragraphs = ArrayList<List<Run>>(2)
        val photos = ArrayList<Photo>(0)
        var link: Link? = null; var quote: Quote? = null
        val reactions = ArrayList<Reaction>(0)
        r.beginObject()
        while (r.hasNext()) when (r.nextName()) {
            "id" -> id = r.nextString()
            "index" -> index = r.nextInt()
            "author" -> author = r.nextString()
            "avatar" -> avatar = r.nextString()
            "minutesAgo" -> minutes = r.nextDouble()
            "paragraphs" -> {
                r.beginArray()
                while (r.hasNext()) {
                    val runs = ArrayList<Run>(8)
                    r.beginArray()
                    while (r.hasNext()) {
                        var t = ""; var s = PLAIN
                        r.beginObject()
                        while (r.hasNext()) when (r.nextName()) {
                            "t" -> t = r.nextString(); "s" -> s = style(r.nextString()); else -> r.skipValue()
                        }
                        r.endObject()
                        runs.add(Run(t, s))
                    }
                    r.endArray()
                    paragraphs.add(runs)
                }
                r.endArray()
            }
            "photos" -> {
                r.beginArray()
                while (r.hasNext()) {
                    var src = ""; var w = 1; var h = 1
                    r.beginObject()
                    while (r.hasNext()) when (r.nextName()) {
                        "src" -> src = r.nextString(); "w" -> w = r.nextInt(); "h" -> h = r.nextInt(); else -> r.skipValue()
                    }
                    r.endObject()
                    photos.add(Photo(src, w, h))
                }
                r.endArray()
            }
            "link" -> {
                var thumb = ""; var title = ""; var desc = ""; var site = ""
                r.beginObject()
                while (r.hasNext()) when (r.nextName()) {
                    "thumb" -> thumb = r.nextString(); "title" -> title = r.nextString()
                    "description" -> desc = r.nextString(); "site" -> site = r.nextString(); else -> r.skipValue()
                }
                r.endObject()
                link = Link(thumb, title, desc, site)
            }
            "quote" -> {
                var a = ""; var e = ""
                r.beginObject()
                while (r.hasNext()) when (r.nextName()) {
                    "author" -> a = r.nextString(); "excerpt" -> e = r.nextString(); else -> r.skipValue()
                }
                r.endObject()
                quote = Quote(a, e)
            }
            "reactions" -> {
                r.beginArray()
                while (r.hasNext()) {
                    var emoji = ""; var count = 0
                    r.beginObject()
                    while (r.hasNext()) when (r.nextName()) {
                        "emoji" -> emoji = r.nextString(); "count" -> count = r.nextInt(); else -> r.skipValue()
                    }
                    r.endObject()
                    reactions.add(Reaction(emoji, count))
                }
                r.endArray()
            }
            else -> r.skipValue()
        }
        r.endObject()
        return Message(id, index, author, avatar, minutes, paragraphs, photos, link, quote, reactions)
    }
}

/**
 * Live mode (SPEC "Live mode"): step k inserts `live-k` (a copy of original message (k*37) % 10000,
 * minutesAgo 0) at the top, and bumps reaction k % n of original message (k*101) % 10000, or the
 * next original message that has reactions. Returns the index (in the original 10,000) bumped.
 */
object Live {
    fun insertSource(k: Int) = (k * 37) % 10_000

    fun bumpTarget(originals: List<Message>, k: Int): Int {
        var i = (k * 101) % 10_000
        while (originals[i].reactions.isEmpty()) i = (i + 1) % 10_000
        return i
    }

    fun bumped(m: Message, k: Int): Message {
        val j = k % m.reactions.size
        return m.withReactions(m.reactions.mapIndexed { i, r -> if (i == j) Reaction(r.emoji, r.count + 1) else r })
    }
}
