# Публикация и обновление cloveY на GitHub

## 1. Проверьте материалы перед публикацией

Публичный репозиторий виден всем. В него попадает история отправляемой ветки,
включая файлы, удалённые из более новых коммитов. Перед публикацией подтвердите,
что у вас есть право распространять весь унаследованный код и ресурсы.

Не публикуйте пароли, токены, закрытые ключи, личные e-mail и имена учётных
записей, домашние пути из логов, историю расчётов и реальные данные полётов.
Проверьте скриншоты и их метаданные. Установщик без подписи, модели, виртуальные
окружения и результаты сборки оставьте локально. Не вставляйте токен в URL,
команду Git, issue или скриншот.

Из PowerShell в корне проекта проверьте файлы, авторов и комментарии коммитов.

```powershell
git status --short --branch
git ls-files
git log --all --format='%h %an <%ae> | %cn <%ce> | %s'
git log --all --stat
git remote -v
```

`.gitignore` защищает новые файлы от случайного добавления. Уже
закоммиченные данные останутся в истории. Если обнаружен действующий секрет,
отзовите или замените его у выдавшего сервиса до любых действий с историей.
[Как GitHub рекомендует удалять секреты из истории](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).

## 2. Проверьте имя и адрес для новых коммитов

Для этого проекта используется аккаунт `kirilys13` и публичный адрес GitHub
`noreply`. Команды ниже настраивают только текущий локальный репозиторий.
[Как GitHub использует адрес noreply](https://docs.github.com/en/account-and-profile/concepts/email-addresses).

```powershell
git config --local user.name kirilys13
git config --local user.email "191761781+kirilys13@users.noreply.github.com"
git config --local --get user.name
git config --local --get user.email
git log -1 --format='%an <%ae>'
```

Имя автора будет видно. Настройки действуют на будущие коммиты. Если нужно
изменить авторов уже существующих коммитов, сделайте резервную копию и отдельно
согласуйте переписывание **до** первой публикации. Оно меняет идентификаторы
коммитов и может нарушить ссылки, подписи и работу других копий. Чистая история
из текущих файлов возможна в новом локальном репозитории, но при этом GitHub
увидит только новый начальный коммит и последующие изменения. Исходную историю
в этом случае сохраните отдельно.

## 3. Обновление через браузер

Исходники `kirilys13/clovey` первоначально загружены через веб-интерфейс
коммитом `Initial Alpha Release`. Скрытые файлы добавлялись там вручную.
Локальная ветка `main` и ветка GitHub имеют разную историю.
[Репозиторий на GitHub](https://github.com/kirilys13/clovey).

1. На вкладке **Code** выберите `main` и откройте **Add file → Upload files**.
   Обычные файлы загружайте с сохранением вложенных папок. В списке перед
   сохранением проверьте пути и убедитесь, что GitHub обновляет нужные файлы.
2. Для скрытого файла откройте его по нужному пути и нажмите карандаш **Edit
   this file**. Для отсутствующего файла выберите **Add file → Create new file**
   и укажите полный путь от корня, включая начальную точку. Вставьте полный
   текст, проверьте отступы YAML и сохраните через **Commit changes**.

## 4. Если git push не работает

В этом случае `curl.exe` подключался к GitHub, а Git сообщал
`Connection was reset` во время TLS-рукопожатия. Причина пока неизвестна.
Ниже собраны уже использованные способы диагностики. Команды `ls-remote`
только читают список ссылок, а `git -c` меняет настройку на одну команду.

```powershell
curl.exe -I https://github.com
git ls-remote --heads https://github.com/kirilys13/clovey.git main
git -c http.sslBackend=schannel ls-remote --heads https://github.com/kirilys13/clovey.git main
git -c http.sslBackend=openssl ls-remote --heads https://github.com/kirilys13/clovey.git main
git -c http.version=HTTP/1.1 ls-remote --heads https://github.com/kirilys13/clovey.git main

$previousGitCurlVerbose = $env:GIT_CURL_VERBOSE
try {
    $env:GIT_CURL_VERBOSE = '1'
    git ls-remote --heads https://github.com/kirilys13/clovey.git main
} finally {
    $env:GIT_CURL_VERBOSE = $previousGitCurlVerbose
}
```

- Сравните, на каком шаге останавливаются `curl.exe` и Git. Перед передачей
  подробного лога уберите заголовки авторизации, адреса, токены и локальные пути.
- Сравните результат с другой сетью, например мобильной точкой доступа.
  Проверьте журнал Kaspersky на события в момент сброса соединения.
- GitHub Desktop помогает сравнить поведение другого клиента. Для диагностики
  достаточно `Fetch origin` в копии, добавленной в Desktop.
- Если HTTPS снова заработал и Git запрашивает вход, выберите **Sign in with
  your browser** в Git Credential Manager. Войдите как `kirilys13` и подтвердите
  доступ в браузере. Проверку сертификатов оставьте включённой.
  [Вход через браузер](https://docs.github.com/en/get-started/git-basics/caching-your-github-credentials-in-git).

### Подключение по SSH через порт 443

SSH на `ssh.github.com:443` использует порт 443 с протоколом SSH. Сеть с
фильтрацией протоколов может блокировать такое подключение.
[Инструкция GitHub](https://docs.github.com/en/authentication/troubleshooting-ssh/using-ssh-over-the-https-port).

1. Подготовьте ключ в PowerShell. Если файл с таким именем уже существует,
   используйте его или выберите новое имя. Для нового ключа задайте пароль.

   ```powershell
   New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.ssh" | Out-Null
   ssh-keygen -t ed25519 -C "clovey-github" -f "$env:USERPROFILE\.ssh\id_ed25519_clovey"
   ```

2. Скопируйте только содержимое файла `id_ed25519_clovey.pub`. В аккаунте
   GitHub откройте **Settings → SSH and GPG keys → New SSH key**, выберите
   **Authentication Key** и вставьте его. **Приватный ключ `id_ed25519_clovey`
   без `.pub` нельзя никому отправлять или помещать в репозиторий.**

   ```powershell
   Get-Content "$env:USERPROFILE\.ssh\id_ed25519_clovey.pub"
   ```

3. Проверьте вход. При первом подключении сверьте отпечаток сервера с
   опубликованным GitHub и подтвердите его только при совпадении. Сообщение
   `Hi kirilys13! You've successfully authenticated` подтверждает вход.
   [Отпечатки SSH-серверов GitHub](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints).

   ```powershell
   ssh -T -p 443 -i "$env:USERPROFILE\.ssh\id_ed25519_clovey" -o IdentitiesOnly=yes git@ssh.github.com
   ```

4. В корне проекта убедитесь, что `origin` указывает на `kirilys13/clovey`.
   Затем настройте ключ только для этой копии и переключите `origin` на SSH.
   Если `origin` отсутствует, замените `set-url` на `add`.

   ```powershell
   git remote get-url origin
   $sshKey = Join-Path $env:USERPROFILE '.ssh/id_ed25519_clovey'
   $sshCommand = 'ssh -i "{0}" -o IdentitiesOnly=yes' -f ($sshKey -replace '\\', '/')
   git config --local core.sshCommand "$sshCommand"
   git remote set-url origin ssh://git@ssh.github.com:443/kirilys13/clovey.git
   git ls-remote --heads origin main
   ```

   Строка с хешем и `refs/heads/main` подтверждает, что Git видит ветку.
   Перед отправкой выберите вариант синхронизации ниже.

## 5. Как потом синхронизировать локальную историю (20 коммитов) с GitHub

На момент веб-загрузки в локальной ветке было 20 коммитов. Ветка GitHub
началась отдельно с `Initial Alpha Release`, после него могли добавиться
веб-правки. Когда подключение заработает, начните со сравнения веток.
Убедитесь, что `origin` указывает на нужный репозиторий. Разберите
незакоммиченные изменения перед переносом файлов и проверьте, какие правки
уже загружены через браузер.

```powershell
git status --short --branch
git remote get-url origin
git fetch origin
git log --oneline --left-right main...origin/main
git diff --name-status origin/main main
git branch backup/local-main main
git branch backup/github-main origin/main
```

Остановитесь, если `fetch` завершился ошибкой. Если имя резервной ветки уже
занято, выберите новое имя и подставьте его в следующие команды. Проверьте
различия в `.gitignore`, `.github` и остальных файлах, которые правились через сайт.

### Вариант A. Опубликовать локальную историю

1. Просмотрите актуальное состояние GitHub по резервной ветке. Сохраните
   нужные изменения с сайта в локальных коммитах, проверьте тесты и
   подготовьте всю локальную историю к публикации по разделу 1.
2. Если вы хотите заменить удалённую `main` и согласны с последствиями,
   используйте `--force-with-lease` с точным хешем просмотренной ветки.

   ```powershell
   $expectedRemoteMain = git rev-parse refs/heads/backup/github-main
   git push "--force-with-lease=refs/heads/main:$expectedRemoteMain" -u origin main
   ```

3. Если Git отклонил команду, снова получите ветку, просмотрите изменения
   и сохраните новый проверенный хеш. Правила защиты ветки также могут
   запретить замену.

Этот вариант заменит историю `main` на GitHub. Веб-коммиты, которых нет в
локальной истории, уйдут из публичной ветки. Ссылки на них и чужие копии
могут потребовать обновления. Локальные резервные ветки сохранят оба состояния.
Проверка ожидаемого хеша защищает от случайной замены изменений, появившихся
после сравнения.

### Вариант Б. Продолжить от истории GitHub

1. Сохраните текущую папку с полной локальной историей. Создайте рядом новую
   копию от GitHub. При подключении по SSH с отдельным ключом предварительно
   задайте `$sshCommand` из раздела 4 в той же сессии PowerShell.

   Для HTTPS выполните:

   ```powershell
   $githubUrl = git remote get-url origin
   git clone "$githubUrl" ../clovey-from-github
   ```

   Для SSH с отдельным ключом выполните:

   ```powershell
   $githubUrl = git remote get-url origin
   git -c "core.sshCommand=$sshCommand" clone "$githubUrl" ../clovey-from-github
   git -C ../clovey-from-github config --local core.sshCommand "$sshCommand"
   ```

2. В новой папке настройте имя и адрес по разделу 2. Перенесите нужные
   изменения из старой папки и проверьте различия через `git diff`. Сохраните
   актуальные веб-правки, прогоните тесты и создайте обычный коммит.
3. Когда будете готовы опубликовать эти изменения, выполните обычный
   `git push` из новой папки.

Этот вариант сохраняет публичную историю и ссылки. Старые локальные коммиты
останутся доступны в исходной папке. При переносе понадобится вручную
разобрать файлы, изменённые в обеих версиях.

## 6. Посмотрите проверки

1. Откройте **Actions → cloveY CI** и выберите запуск для последнего коммита
   в `main`. Если Actions отключены, включите их в настройках репозитория.
2. Проверьте три задания матрицы `cpu-checks`: Windows с Python 3.13, Linux
   с Python 3.11 и macOS с Python 3.13. Раскройте шаг, чтобы увидеть вывод.
   [Где смотреть историю и логи](https://docs.github.com/en/actions/how-tos/monitor-workflows/view-workflow-run-history).
3. Если шаг красный, прочитайте первое сообщение об ошибке и отметьте ОС,
   версию Python и команду. Воспроизведите её локально в окружении из
   [README](../README.ru.md#проверка-проекта), когда это возможно.
4. Если ошибка в проекте, исправьте её отдельным коммитом и загрузите правку
   выбранным способом. Если это временный сбой сети или исполнителя, выберите
   **Re-run failed jobs**. При обсуждении ошибки присылайте обезличенный
   фрагмент лога. [Повторный запуск заданий](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs).

Для закрытых сообщений о безопасности владелец может включить **Private
vulnerability reporting** в настройках репозитория. [Инструкция GitHub](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/configure-vulnerability-reporting/configure-for-a-repository).

Английские описание, темы и черновик первого релиза собраны в одном файле.
[Тексты для GitHub](GITHUB_RELEASE_DRAFT.md).
