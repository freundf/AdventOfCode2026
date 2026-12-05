module Util (readDayInput) where

import Data.Text (Text)
import Data.Text.IO qualified as TIO
import Text.Printf (printf)

readDayInput :: Int -> Bool -> IO Text
readDayInput day useExample =
  let path =
        if useExample
          then printf "../input/example/%d.txt" day
          else printf "../input/%d.txt" day
   in TIO.readFile path