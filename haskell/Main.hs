module Main where

import Day01 qualified as Day01
import System.Environment (getArgs)
import Text.Read (readMaybe)
import GHC.Clock (getMonotonicTimeNSec)
import Text.Printf (printf)

main :: IO ()
main = do
  args <- getArgs
  let useExample = any (`elem` ["--example", "-e"]) args
      dayStrs = filter (`notElem` ["--example", "-e"]) args
  case dayStrs of
    [s] | Just day <- readMaybe s -> runDay day useExample
    _ -> putStrLn "Usage: cabal run aoc2026 -- <day> [--example | -e]"

runDay :: Int -> Bool -> IO ()
runDay day useExample = do
  start <- getMonotonicTimeNSec
  case day of
    1 -> Day01.solve useExample
    _ -> putStrLn $ "Day not implemented yet: " <> show day
  end <- getMonotonicTimeNSec
  let elapsedMs = fromIntegral (end - start) / 1e6 :: Double
  printf "Day %d finished in %.3f ms\n" day elapsedMs