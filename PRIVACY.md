<a name="en"></a>

# Privacy notice: Discord activity statistics

[Русская версия](#ru) · Last updated: 24 December 2026

This page is for members of the Discord server whose message history is used in this project. The name of the server is not published here.

**In short:** a script counts how active the server is. It does not save message texts or nicknames, it creates no profiles or rankings of members, and you can opt out at any time.

## Who is responsible

Illia Sukhikh, owner of the server. Contact: a direct message on Discord or illia.sukhikh.data@gmail.com.

## What the script collects

It reads the message history of the server's text channels and threads, including closed and archived ones, through the official Discord API. For each message:

| Data | Saved? | Why |
|---|---|---|
| Message ID | yes | so that no message is counted twice |
| Channel | yes | to see which topics are active |
| Date and time | yes | to count by hour, day and month |
| Author | only as a code | to count how many people write and how many come back |
| Text, images, files, links | no | |
| Nickname, Discord ID, avatar, roles | no | |

Direct messages and voice channels are not read at all. Messages from bots and system notices are skipped.

While the script runs, Discord also sends it the ID and nickname of the author. The script turns the ID into a code and saves neither the ID nor the nickname. The bot does not ask Discord for access to message texts.

## What the author code is

The code is calculated from the Discord ID with a secret key that only I have (HMAC-SHA256). The same person always gets the same code, otherwise it would be impossible to count how many people came back.

The data is pseudonymous, not anonymous. With the key I can calculate the code of a Discord ID that I know, and a message ID leads back to the message on the server. I use this only to answer a request from the person concerned. I do not publish the table or pass it on.

## What the data is used for

1. **Reports for the server team:** when members are most active, how many come back after their first month, when to run events.
2. **My public portfolio:** code and summary numbers in this repository. Groups of fewer than 5 people are not shown.

The data is not used for profiles or rankings of members, moderation decisions, advertising or AI training, and it is not sold. Nobody else gets the raw records, not even the server team or AI services.

Legal basis: legitimate interest, Art. 6(1)(f) GDPR. I run this community and want to understand and improve it, and I show the method in my portfolio.

## Where the data is kept and for how long

In a password-protected database on my own computer, on an encrypted disk. The records are not uploaded to the cloud.

I delete the records by 30 June 2027 at the latest. If the project ends earlier, I delete them earlier. After that only summary numbers and charts remain.

## How to opt out or delete your data

Send me a direct message on Discord. You do not have to give a reason. Parents can do this for their child.

I delete your records within 7 days. Your code stays on an exclusion list so that the script skips you next time. The list is deleted together with the records.

You can also ask what is stored about you and get a copy, have it corrected or have its use restricted. If you write by e-mail, I will ask you to confirm that the Discord account is yours.

If you delete a message on Discord, its record here is not removed automatically. Write to me and I will remove it.

**Have you left the server?** Your old messages may still be in its history. You have the same rights: please write by e-mail.

You can also complain to a data protection authority, for example in the country where you live.

## Changes

If I want to collect anything else, for example activity in voice channels, I will update this page and announce it on the server before I start.

---

<a name="ru"></a>

# Конфиденциальность: статистика активности Discord-сервера

[English version](#en) · Обновлено 24 декабря 2026

Эта страница для участников Discord-сервера, по истории которого считается статистика. Название сервера здесь не указано.

**Коротко:** скрипт считает, насколько активен сервер. Тексты сообщений и ники он не сохраняет, профилей и рейтингов участников не создаёт, отказаться можно в любой момент.

## Кто отвечает за данные

Illia Sukhikh, владелец сервера. Связь: личное сообщение в Discord или illia.sukhikh.data@gmail.com.

## Что собирает скрипт

Он читает историю текстовых каналов и веток сервера, включая закрытые и архивные, через официальный API Discord. По каждому сообщению:

| Данные | Сохраняются? | Зачем |
|---|---|---|
| ID сообщения | да | чтобы не посчитать одно сообщение дважды |
| Канал | да | чтобы видеть, какие темы активны |
| Дата и время | да | чтобы считать по часам, дням и месяцам |
| Автор | только в виде кода | чтобы посчитать, сколько людей пишет и сколько возвращается |
| Текст, картинки, файлы, ссылки | нет | |
| Ник, Discord ID, аватар, роли | нет | |

Личные сообщения и голосовые каналы скрипт не читает совсем. Сообщения ботов и системные уведомления он пропускает.

Пока скрипт работает, Discord присылает ему и ID автора, и ник. Скрипт превращает ID в код, а сами ID и ник не сохраняет. Доступ к текстам сообщений бот у Discord не запрашивает.

## Что такое код автора

Код вычисляется из Discord ID с помощью секретного ключа, который есть только у меня (HMAC-SHA256). У одного человека код всегда одинаковый, иначе нельзя посчитать, сколько людей вернулось.

Эти данные псевдонимизированы, но не анонимны. С ключом я могу вычислить код для известного мне Discord ID, а по ID сообщения можно найти само сообщение на сервере. Я пользуюсь этим, только чтобы выполнить просьбу самого участника. Таблицу я не публикую и никому не передаю.

## Для чего нужны данные

1. **Отчёты для команды сервера:** когда участники активнее всего, сколько людей возвращается после первого месяца, на какое время ставить события.
2. **Моё открытое портфолио:** код и сводные цифры в этом репозитории. Группы меньше 5 человек не показываются.

Данные не используются для профилей и рейтингов участников, решений модерации, рекламы и обучения AI и не продаются. Сырые записи не получает никто другой, в том числе команда сервера и AI-сервисы.

Правовое основание: законный интерес, ст. 6 (1) (f) GDPR (DSGVO). Я веду это сообщество, хочу понимать его и улучшать, а метод показываю в портфолио.

## Где и сколько хранятся данные

В базе данных с паролем на моём компьютере, на зашифрованном диске. В облако записи не загружаются.

Записи я удалю не позже 30 июня 2027 года. Если проект закончится раньше, удалю раньше. После этого останутся только сводные цифры и графики.

## Как отказаться или удалить свои данные

Напишите мне личное сообщение в Discord. Причину объяснять не нужно. За ребёнка могут написать родители.

Я удалю ваши записи в течение 7 дней. Ваш код останется в списке исключений, чтобы скрипт пропускал вас и дальше. Этот список удаляется вместе с записями.

Можно также узнать, что о вас хранится, и получить копию, исправить данные или ограничить их использование. Если пишете по почте, я попрошу подтвердить, что аккаунт Discord ваш.

Если вы удалите сообщение в Discord, запись о нём здесь сама не исчезнет. Напишите мне, и я её удалю.

**Вы уже ушли с сервера?** Ваши старые сообщения могут оставаться в истории. Права у вас те же: напишите мне на почту.

Можно также пожаловаться в орган по защите данных, например в стране, где вы живёте.

## Изменения

Если я захочу собирать что-то ещё, например активность в голосовых каналах, я обновлю эту страницу и напишу об этом на сервере до начала сбора.
