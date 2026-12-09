#!/usr/bin/env bash
# Downloads the source clips from the shared Drive folder + the music track.
# Usage: ./fetch_sources.sh SRC_DIR
set -euo pipefail
D=${1:?SRC_DIR}; mkdir -p "$D"
get() { curl -sSL -o "$D/$2" "https://drive.usercontent.google.com/download?id=$1&export=download&confirm=t"; }
get 1J_1djnDL1k3CoXO9RNzo_tHaYmv0Q8KB e0bf.mp4
get 1Aej33Dmw5V1Nyz0sZbNcWro7l4jodweg IMG_9028.MOV
get 1BvPdW73D1dHLjvIBfb1OroOwcUpP0DMm IMG_9029.MOV
get 1lt9DpQ1r8iaEzvgNuNBNz_QxqjPa-AOL IMG_9030.MOV
get 1mHX-hUt-3uGl-uZPSJRx5HM-byG0d8M8 IMG_9031.MOV
get 1KJy5WqQXjmMLlrzIbJQVdoDItQ63IKUw IMG_9032.MOV
get 1yvlUCmDFaDSHfEeKVPH7PBqEHQWA-ZWo IMG_9033.MOV
get 1QOf3sJkEoDCzgyrkkbnRCCCREybMhVtJ IMG_9034.MOV
get 1QCWiVXWJRsvr8stYPF2hB0HBIew0y8PH IMG_9035.MOV
get 1g7DHjBJ40D05BMoGAdRCcg8nNg9FGdeT IMG_9036.MOV
get 1bQfcVK9iBzM6mEx3zRRm5cG2_EscODzL IMG_9040.MOV
get 1HqHL6Wysiq39u4xWn2EgXmNwZw8_zQsx IMG_9045.MOV
get 1_ZUTaG8go7UUgvqR7CQB3SaxgbtHQJfZ IMG_9047.MOV
get 170Xor_DhF4aomIzzb2MkrKvpIUR2n-kh IMG_9048.MOV
get 1oBaeWCdkhBy5yrtliU4IQ18JIz3ALbff IMG_9049.MOV
get 10cYFPYcvRdAhqzI_gLaoHUk4c5aTDKXe IMG_9050.MOV
get 1jShDWoySooruOJb0_PJ8bLQbM3yk__cJ logo_src.png
get 1kvCWWzKjfg2ngTJ0fenYr5YeiApAtsSd n4474.mp4
get 1bTwSZXkr8XHgA7iygWiMgFbGPWnVKB-5 dji1.mp4
get 14skO0EsT4lwUAIexzG2pPmrGNYHwlnjj dji2.mp4
get 1wR2-cOaJUgCoGYd0tOXn3WK2uxpimD1I dji3.mp4
# second folder (1yG-IzdZKjUoXqq7h2pJ52UPvFNToDX6x)
get 1uKn2rthrwM-aZmVqVIJDlmo1PJbdbvEQ IMG_9053.MOV
get 156fosKPVSParPtZlKQ2QV1oUXWB-qAsN IMG_9054.MOV
curl -sSL -o "$D/music_130.mp3" https://assets.mixkit.co/music/130/130.mp3
echo "sources -> $D  (copy the reference reel there as example.mp4 by hand)"
