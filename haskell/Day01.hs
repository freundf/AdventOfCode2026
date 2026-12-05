module Day01 (solve) where

import Data.List (sortBy)
import Data.Map.Strict (Map)
import qualified Data.Map.Strict as Map
import Data.Ord (Down (..), comparing)
import Data.Text (Text)
import qualified Data.Text as T
import qualified Data.Text.Read as TR
import Data.Function (on)

import Util (readDayInput)

parse :: Text -> Map Int Int
parse = foldl' step Map.empty . T.lines
  where
    step acc rawLine =
      let line = T.strip rawLine
      in case TR.decimal line of
        Right (n, rest) | T.null rest -> Map.insertWith (+) n 1 acc
        _ -> acc

topKWith :: Int -> (Int -> Int -> Ordering) -> Map Int Int -> [Int]
topKWith k cmp = map fst . take k . sortBy (cmp `on` snd) . Map.toList

part1 :: Text -> Int
part1 = product . topKWith 3 (comparing Down) . parse

part2 :: Text -> Int
part2 = product . topKWith 3 compare . parse

solve :: Bool -> IO ()
solve useExample = do
  input <- readDayInput 1 useExample
  putStrLn $ "Part 1: " <> show (part1 input)
  putStrLn $ "Part 2: " <> show (part2 input)