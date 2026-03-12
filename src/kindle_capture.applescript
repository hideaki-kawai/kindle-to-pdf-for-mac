-- Kindle to PDF Capture Script
-- This script captures pages from Kindle for Mac app and generates PDF

-- Configuration
property outputFolder: missing value
property waitTime: 6.0
property maxPages: 9999  -- Maximum pages (actually stops when same page detected)
property marginTop: 80
property marginBottom: 30
property marginLeft: 20
property marginRight: 20
property samePageThreshold: 10 -- Number of identical pages before stopping

-- Initialize
on run
    -- Use environment variable for output folder, or default to home directory
    try
        set outputFolder to system attribute "KINDLE_PDF_OUTPUT"
        if outputFolder is "" or outputFolder is missing value then
            set outputFolder to POSIX path of (path to home folder) & "kindle-pdf/capture/"
        end if
    on error
        set outputFolder to POSIX path of (path to home folder) & "kindle-pdf/capture/"
    end try

    -- Create output folder
    do shell script "mkdir -p " & quoted form of outputFolder

    -- Check if Kindle is running
    if not isAppRunning("Kindle") then
        -- display dialog "Kindle for Macアプリが起動していません。先にKindleアプリを起動して本を開いてください。" buttons {"OK"} default button "OK" with icon stop
        return "Kindle not running"
    end if

    -- Activate Kindle
    tell application "Amazon Kindle" to activate
    delay 1

    -- Get window information
    set windowInfo to getWindowInfo()
    if windowInfo is missing value then
        -- display dialog "Kindleウィンドウが見つかりません。本を開いてから再実行してください。" buttons {"OK"} default button "OK" with icon stop
        return "Window not found"
    end if

    -- Extract window position and size
    set winX to item 1 of windowInfo
    set winY to item 2 of windowInfo
    set winWidth to item 3 of windowInfo
    set winHeight to item 4 of windowInfo

    -- Calculate capture area (excluding title bar and margins)
    set captureX to winX + marginLeft
    set captureY to winY + marginTop
    set captureWidth to winWidth - marginLeft - marginRight
    set captureHeight to winHeight - marginTop - marginBottom

    if captureWidth < 100 or captureHeight < 100 then
        -- display dialog "ウィンドウサイズが小さすぎます。Kindleウィンドウを大きくしてください。" buttons {"OK"} default button "OK" with icon stop
        return "Window too small"
    end if

    -- Start capturing (auto mode, no dialog)
    -- display dialog "キャプチャを開始します。Kindleアプリがアクティブな状態で続けてください。" buttons {"開始"} default button "開始"

    set totalPages to capturePages(outputFolder, captureX, captureY, captureWidth, captureHeight)

    -- Save progress to JSON
    set progressJSON to "{\"total_pages\": " & totalPages & ", \"output_folder\": \"" & outputFolder & "\"}"
    do shell script "echo " & quoted form of progressJSON & " > " & quoted form of (outputFolder & "progress.json")

    -- Notify completion (auto mode, no dialog)
    -- display dialog "キャプチャ完了！" & return & return & "総ページ数: " & totalPages buttons {"OK"} default button "OK" with icon note

    return totalPages
end run

-- Capture pages loop
on capturePages(folderPath, x, y, w, h)
    set pageNum to 1
    set prevHash to ""
    set sameCount to 0

    tell application "System Events"
        tell process "Kindle"
            -- 最初にクリックしてフォーカスを当てる
            set frontWindow to front window
            set winPos to position of frontWindow
            set winSize to size of frontWindow
            set centerX to (item 1 of winPos) + (item 1 of winSize) / 2
            set centerY to (item 2 of winPos) + (item 2 of winSize) / 2

            click at {centerX, centerY}
            delay 1

            repeat while pageNum ≤ maxPages
                -- Capture current page
                set imagePath to folderPath & "page_" & (pageNum as string) & ".png"

                -- Use screencapture command
                set captureCmd to "screencapture -R " & (x as string) & "," & (y as string) & "," & (w as string) & "," & (h as string) & " " & quoted form of imagePath
                do shell script captureCmd

                -- Calculate MD5 hash of captured image
                set currentHash to my calculateMD5(imagePath)

                -- Check if same as previous page
                if currentHash is equal to prevHash then
                    set sameCount to sameCount + 1
                    log "Same page detected (" & (sameCount as string) & "/" & (samePageThreshold as string) & ")"

                    -- Stop if we've seen the same page multiple times
                    if sameCount ≥ samePageThreshold then
                        -- Delete the last duplicate captures
                        repeat with i from (sameCount) to 1 by -1
                            set dupPage to pageNum - i
                            do shell script "rm -f " & quoted form of (folderPath & "page_" & (dupPage as string) & ".png")
                        end repeat
                        set pageNum to pageNum - sameCount
                        exit repeat
                    end if
                else
                    set prevHash to currentHash
                    set sameCount to 0
                end if

                -- Show progress in log
                log "Captured page " & (pageNum as string) & " (hash: " & currentHash & ")"

                -- Turn to next page (Space key = key code 49)
                key code 49
                delay waitTime

                set pageNum to pageNum + 1
            end repeat
        end tell
    end tell

    return pageNum - 1
end capturePages

-- Get Kindle window position and size
on getWindowInfo()
    try
        tell application "System Events"
            tell process "Kindle"
                set frontWindow to front window
                set winPos to position of frontWindow
                set winSize to size of frontWindow
                return {item 1 of winPos, item 2 of winPos, item 1 of winSize, item 2 of winSize}
            end tell
        end tell
    on error
        return missing value
    end try
end getWindowInfo

-- Calculate MD5 hash of a file
on calculateMD5(filePath)
    try
        set hashResult to do shell script "md5 -q " & quoted form of filePath
        return hashResult
    on error
        return ""
    end try
end calculateMD5

-- Check if application is running
on isAppRunning(appName)
    tell application "System Events"
        return (name of processes) contains appName
    end tell
end isAppRunning
